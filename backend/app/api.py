import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import agent, commerce
from .database import get_db
from .models import Cart, Order, User
from .schemas import (
    CartMutation,
    CartQuantityInput,
    ChatInput,
    LoginInput,
    PlaceOrderInput,
    ProfileInput,
    RegisterInput,
    TokenOutput,
    UserOutput,
)
from .security import create_access_token, current_user, hash_password, user_output, verify_password

router = APIRouter(prefix="/api")
VALID_DIETS = {"veg", "nonveg", "jain", "eggetarian"}


def _validate_profile(diet: str, allergens: list[str], budget: int) -> None:
    if diet not in VALID_DIETS:
        raise HTTPException(status_code=422, detail="Diet must be veg, nonveg, Jain, or eggetarian")
    if any(not item.strip() or len(item) > 80 for item in allergens):
        raise HTTPException(status_code=422, detail="Allergen names must be non-empty and at most 80 characters")
    if not 1 <= budget <= 100000:
        raise HTTPException(status_code=422, detail="Budget must be between ₹1 and ₹100,000")


def _validate_city(city: str) -> None:
    if city.strip().casefold() not in {"bengaluru", "mumbai", "delhi", "hyderabad", "chennai", "pune"}:
        raise HTTPException(status_code=422, detail="City must be one of the six cities in the official dataset")


@router.post("/auth/register")
def register(payload: RegisterInput, db: Session = Depends(get_db)):
    _validate_profile(payload.diet, payload.allergens, payload.budget)
    _validate_city(payload.city)
    email = payload.email.strip().casefold()
    if "@" not in email or len(email) > 255:
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        diet=payload.diet,
        allergens_json=json.dumps([item.strip() for item in payload.allergens]),
        city=payload.city.strip(),
        address=payload.address.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        budget=payload.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_access_token(user.id), "user": user_output(user)}


@router.post("/auth/login")
def login(payload: LoginInput, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.strip().casefold()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    return {"token": create_access_token(user.id), "user": user_output(user)}


@router.get("/profile", response_model=UserOutput)
def get_profile(user: User = Depends(current_user)):
    return user_output(user)


@router.put("/profile", response_model=UserOutput)
def update_profile(payload: ProfileInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    _validate_profile(payload.diet, payload.allergens, payload.budget)
    _validate_city(payload.city)
    user.diet = payload.diet
    user.allergens_json = json.dumps([item.strip() for item in payload.allergens])
    user.city = payload.city.strip()
    user.address = payload.address.strip()
    user.latitude = payload.latitude
    user.longitude = payload.longitude
    user.budget = payload.budget
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if cart is not None:
        for item in cart.items:
            commerce.assert_dish_safe(user, item.dish)
            if item.dish.restaurant.city.casefold() != user.city.casefold():
                raise HTTPException(status_code=409, detail="Remove out-of-city cart items before changing your city")
        total = sum(item.dish.price * item.quantity for item in cart.items) + commerce.DELIVERY_FEE
        if total > user.budget:
            raise HTTPException(status_code=409, detail="Remove cart items or raise the budget before changing this profile")
    db.commit()
    db.refresh(user)
    return user_output(user)


@router.post("/eval/token", response_model=TokenOutput)
def evaluation_token(payload: ProfileInput, db: Session = Depends(get_db)):
    _validate_profile(payload.diet, payload.allergens, payload.budget)
    _validate_city(payload.city)
    user = User(
        email=f"eval-{uuid.uuid4()}@twiggy.local",
        password_hash=hash_password(str(uuid.uuid4())),
        diet=payload.diet,
        allergens_json=json.dumps([item.strip() for item in payload.allergens]),
        city=payload.city.strip(),
        address=payload.address.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        budget=payload.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_access_token(user.id)}


@router.get("/restaurants")
def list_restaurants(
    cuisine: str | None = None,
    max_price: int | None = Query(default=None, ge=0),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    jain_friendly: bool = False,
    max_eta_minutes: int | None = Query(default=None, ge=1),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    results = commerce.search_restaurants(
        db, user, cuisine=cuisine, max_price=max_price,
        min_rating=min_rating, jain_friendly=jain_friendly,
        max_eta_minutes=max_eta_minutes,
    )
    return {"restaurants": results, "count": len(results)}


@router.get("/restaurants/{restaurant_id}/menu")
def restaurant_menu(restaurant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"restaurant_id": restaurant_id, "dishes": commerce.menu(db, user, restaurant_id)}


@router.get("/cart")
def get_cart(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return commerce.cart_payload(db, user)


@router.post("/cart/items")
def add_cart_item(payload: CartMutation, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return commerce.add_to_cart(db, user, payload.dish_id, payload.quantity)


@router.patch("/cart/items/{dish_id}")
def change_cart_item(dish_id: str, payload: CartQuantityInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return commerce.update_cart_item(db, user, dish_id, payload.quantity)


@router.delete("/cart")
def clear_cart(user: User = Depends(current_user), db: Session = Depends(get_db)):
    cart = commerce.ensure_cart(db, user)
    cart.items.clear()
    db.commit()
    return commerce.cart_payload(db, user)


@router.post("/orders/preview")
def preview_order(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return commerce.preview_order(db, user)


def start_order_simulator(order_id: str) -> None:
    commerce.start_order_simulator(order_id)


@router.post("/orders/place")
def place_order(payload: PlaceOrderInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    result = commerce.place_order(db, user, payload.confirmation_id, payload.user_confirmed)
    start_order_simulator(result["order_id"])
    return result


@router.get("/orders/{order_id}")
def get_order(order_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    result = commerce.track_order(db, user, order_id)
    order = db.get(Order, order_id)
    result["items"] = json.loads(order.items_json)
    result["restaurant_id"] = order.restaurant_id
    return result


@router.post("/orders/{order_id}/cancel")
def cancel_order(order_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return commerce.cancel_order(db, user, order_id)


@router.post("/orders/{order_id}/advance")
def advance_order(order_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    order = commerce.advance_order(db, order)
    return commerce.track_order(db, user, order_id)


@router.post("/agent/chat")
async def agent_chat(payload: ChatInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return await agent.chat(db, user, payload.message, payload.conversation_id)


@router.post("/agent/chat/stream")
async def agent_chat_stream(payload: ChatInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    async def events():
        yield "event: status\ndata: {\"status\":\"thinking\"}\n\n"
        async for kind, value in agent.stream_chat(db, user, payload.message, payload.conversation_id):
            if kind == "text":
                yield f"event: token\ndata: {json.dumps({'text': value})}\n\n"
            elif kind == "result":
                yield f"event: result\ndata: {json.dumps(value)}\n\n"
            elif kind == "error":
                detail = value.detail if isinstance(value, HTTPException) else "Agent request failed"
                yield f"event: error\ndata: {json.dumps({'detail': detail})}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

