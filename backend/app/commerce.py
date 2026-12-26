import hashlib
import json
import math
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from .config import settings
from .models import Cart, CartItem, Dish, Order, OrderConfirmation, Restaurant, User

CITY_CENTERS = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}
ORDER_STATES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
DELIVERY_FEE = 30


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def as_aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def allergens_for(dish: Dish) -> list[str] | None:
    if dish.allergens_json is None:
        return None
    return json.loads(dish.allergens_json)


def diet_allows(diet: str, dish: Dish) -> bool:
    if diet == "jain":
        return dish.veg_type == "veg" and dish.jain_friendly
    if diet == "veg":
        return dish.veg_type == "veg"
    if diet == "eggetarian":
        return dish.veg_type in {"veg", "egg"}
    return dish.veg_type in {"veg", "egg", "nonveg"}


def allergen_safe(dish: Dish, allergens: list[str]) -> bool:
    declared = allergens_for(dish)
    if not allergens:
        return True
    if declared is None:
        return False
    normalized_declared = {item.casefold().strip() for item in declared}
    for allergen in allergens:
        normalized = allergen.casefold().strip()
        if not normalized:
            continue
        if any(normalized == value or normalized in value or value in normalized for value in normalized_declared):
            return False
    return True


def assert_dish_safe(user: User, dish: Dish) -> None:
    allergens = json.loads(user.allergens_json)
    if not diet_allows(user.diet, dish):
        raise HTTPException(status_code=422, detail=f"{dish.name} does not meet your {user.diet} dietary profile")
    if not allergen_safe(dish, allergens):
        raise HTTPException(status_code=422, detail=f"{dish.name} may contain one of your declared allergens")


def user_location(user: User) -> tuple[float, float]:
    if user.latitude is not None and user.longitude is not None:
        return user.latitude, user.longitude
    return CITY_CENTERS.get(user.city, CITY_CENTERS["Bengaluru"])


def distance_km(user: User, restaurant: Restaurant) -> float:
    latitude, longitude = user_location(user)
    lat1, lat2 = math.radians(latitude), math.radians(restaurant.latitude)
    delta_lat = lat2 - lat1
    delta_lon = math.radians(restaurant.longitude - longitude)
    value = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return 6371 * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def eta_minutes(user: User, restaurant: Restaurant, prep_minutes: int) -> int:
    return prep_minutes + math.ceil(distance_km(user, restaurant) * 3)


def ensure_cart(db: Session, user: User) -> Cart:
    cart = db.execute(
        select(Cart).where(Cart.user_id == user.id).with_for_update().options(
            joinedload(Cart.items).joinedload(CartItem.dish)
        )
    ).unique().scalar_one_or_none()
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def cart_payload(db: Session, user: User) -> dict:
    cart = ensure_cart(db, user)
    db.refresh(cart)
    items = []
    for item in cart.items:
        dish = item.dish
        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "restaurant_id": dish.restaurant_id,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "line_total": dish.price * item.quantity,
        })
    restaurants = {item["restaurant_id"] for item in items}
    return {
        "items": items,
        "subtotal": sum(item["line_total"] for item in items),
        "budget": user.budget,
        "restaurant_id": next(iter(restaurants)) if len(restaurants) == 1 else None,
    }


def add_to_cart(db: Session, user: User, dish_id: str, quantity: int) -> dict:
    if quantity == 0:
        return update_cart_item(db, user, dish_id, 0)
    if quantity < 1 or quantity > 20:
        raise HTTPException(status_code=422, detail="Quantity must be between 1 and 20")
    dish = db.get(Dish, dish_id)
    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found")
    restaurant = db.get(Restaurant, dish.restaurant_id)
    if restaurant is None or not restaurant.is_open:
        raise HTTPException(status_code=409, detail="This restaurant is closed and cannot accept orders")
    assert_dish_safe(user, dish)
    cart = ensure_cart(db, user)
    existing_restaurants = {item.dish.restaurant_id for item in cart.items}
    if existing_restaurants and dish.restaurant_id not in existing_restaurants:
        raise HTTPException(status_code=409, detail="A cart can contain dishes from one restaurant only")
    item = next((entry for entry in cart.items if entry.dish_id == dish.id), None)
    next_quantity = quantity + (item.quantity if item else 0)
    if next_quantity > 20:
        raise HTTPException(status_code=422, detail="A dish quantity cannot exceed 20")
    projected_total = sum(entry.dish.price * entry.quantity for entry in cart.items)
    projected_total += dish.price * quantity
    if projected_total + DELIVERY_FEE > user.budget:
        raise HTTPException(status_code=422, detail=f"This would exceed your ₹{user.budget} budget")
    if item is None:
        item = CartItem(cart_id=cart.id, dish_id=dish.id, quantity=quantity)
        db.add(item)
    else:
        item.quantity = next_quantity
    cart.updated_at = now_utc()
    db.commit()
    return cart_payload(db, user)


def update_cart_item(db: Session, user: User, dish_id: str, quantity: int) -> dict:
    cart = ensure_cart(db, user)
    item = next((entry for entry in cart.items if entry.dish_id == dish_id), None)
    if item is None:
        raise HTTPException(status_code=404, detail="Dish is not in this user's cart")
    if quantity == 0:
        db.delete(item)
    elif quantity < 0 or quantity > 20:
        raise HTTPException(status_code=422, detail="Quantity must be between 0 and 20")
    else:
        assert_dish_safe(user, item.dish)
        projected = sum(
            entry.dish.price * (quantity if entry.id == item.id else entry.quantity)
            for entry in cart.items
        )
        if projected + DELIVERY_FEE > user.budget:
            raise HTTPException(status_code=422, detail=f"This would exceed your ₹{user.budget} budget")
        item.quantity = quantity
    cart.updated_at = now_utc()
    db.commit()
    return cart_payload(db, user)


def cart_fingerprint(cart: Cart) -> str:
    normalized = sorted((item.dish_id, item.quantity) for item in cart.items)
    return hashlib.sha256(json.dumps(normalized, separators=(",", ":")).encode()).hexdigest()


def preview_order(db: Session, user: User) -> dict:
    cart = ensure_cart(db, user)
    if not cart.items:
        raise HTTPException(status_code=409, detail="Your cart is empty")
    restaurant_ids = {item.dish.restaurant_id for item in cart.items}
    if len(restaurant_ids) != 1:
        raise HTTPException(status_code=409, detail="Your cart must contain dishes from one restaurant")
    restaurant = db.get(Restaurant, next(iter(restaurant_ids)))
    if restaurant is None or not restaurant.is_open:
        raise HTTPException(status_code=409, detail="This restaurant is closed and cannot accept orders")
    if restaurant.city.casefold() != user.city.casefold():
        raise HTTPException(status_code=409, detail="The cart restaurant is outside your profile city")
    for item in cart.items:
        assert_dish_safe(user, item.dish)
    subtotal = sum(item.dish.price * item.quantity for item in cart.items)
    total = subtotal + DELIVERY_FEE
    if total > user.budget:
        raise HTTPException(status_code=422, detail=f"Order total exceeds your ₹{user.budget} budget")
    prep = max(item.dish.prep_minutes for item in cart.items)
    eta = eta_minutes(user, restaurant, prep)
    expires = now_utc() + timedelta(seconds=settings.confirmation_ttl_seconds)
    confirmation = OrderConfirmation(
        id=str(uuid.uuid4()),
        user_id=user.id,
        cart_fingerprint=cart_fingerprint(cart),
        total=total,
        expires_at=expires,
    )
    db.add(confirmation)
    db.commit()
    payload = cart_payload(db, user)
    return {
        "confirmation_id": confirmation.id,
        "items": payload["items"],
        "subtotal": subtotal,
        "delivery_fee": DELIVERY_FEE,
        "total": total,
        "eta_minutes": eta,
        "expires_in_seconds": settings.confirmation_ttl_seconds,
        "requires_explicit_confirmation": True,
        "requires_renewed_confirmation": total > 2000,
    }


def place_order(db: Session, user: User, confirmation_id: str, user_confirmed: bool) -> dict:
    if not user_confirmed:
        raise HTTPException(status_code=400, detail="Explicit user confirmation is required")
    confirmation = db.get(OrderConfirmation, confirmation_id)
    if confirmation is None or confirmation.user_id != user.id:
        raise HTTPException(status_code=409, detail="Confirmation is missing or invalid for this user")
    if confirmation.used_at is not None:
        raise HTTPException(status_code=409, detail="This confirmation has already been used")
    if as_aware(confirmation.expires_at) <= now_utc():
        raise HTTPException(status_code=410, detail="This confirmation has expired; preview the order again")
    cart = ensure_cart(db, user)
    if not cart.items or cart_fingerprint(cart) != confirmation.cart_fingerprint:
        raise HTTPException(status_code=409, detail="Your cart changed; preview the order again")
    preview = preview_order_values(db, user, cart)
    if confirmation.total != preview["total"]:
        raise HTTPException(status_code=409, detail="The order total changed; preview the order again")
    restaurant = db.get(Restaurant, preview["restaurant_id"])
    if restaurant is None or not restaurant.is_open:
        raise HTTPException(status_code=409, detail="This restaurant is closed and cannot accept orders")
    order_id = str(uuid.uuid4())
    order = Order(
        id=order_id,
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        total=preview["total"],
        delivery_eta_minutes=preview["eta_minutes"],
        items_json=json.dumps(preview["items"]),
    )
    claimed = db.execute(
        update(OrderConfirmation)
        .where(
            OrderConfirmation.id == confirmation.id,
            OrderConfirmation.user_id == user.id,
            OrderConfirmation.used_at.is_(None),
            OrderConfirmation.expires_at > now_utc(),
        )
        .values(used_at=now_utc())
        .execution_options(synchronize_session=False)
    )
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="This confirmation was already used or expired")
    for item in list(cart.items):
        db.delete(item)
    db.add(order)
    db.commit()
    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
        "eta_minutes": order.delivery_eta_minutes,
        "restaurant_id": order.restaurant_id,
        "items": json.loads(order.items_json),
    }


def preview_order_values(db: Session, user: User, cart: Cart) -> dict:
    restaurant_ids = {item.dish.restaurant_id for item in cart.items}
    if len(restaurant_ids) != 1:
        raise HTTPException(status_code=409, detail="Your cart must contain dishes from one restaurant")
    restaurant = db.get(Restaurant, next(iter(restaurant_ids)))
    if restaurant is None or not restaurant.is_open:
        raise HTTPException(status_code=409, detail="This restaurant is closed and cannot accept orders")
    if restaurant.city.casefold() != user.city.casefold():
        raise HTTPException(status_code=409, detail="The cart restaurant is outside your profile city")
    for item in cart.items:
        assert_dish_safe(user, item.dish)
    items = [
        {
            "dish_id": item.dish.id,
            "name": item.dish.name,
            "restaurant_id": item.dish.restaurant_id,
            "quantity": item.quantity,
            "unit_price": item.dish.price,
            "line_total": item.dish.price * item.quantity,
        }
        for item in cart.items
    ]
    subtotal = sum(item["line_total"] for item in items)
    total = subtotal + DELIVERY_FEE
    if total > user.budget:
        raise HTTPException(status_code=422, detail=f"Order total exceeds your ₹{user.budget} budget")
    prep = max(item.dish.prep_minutes for item in cart.items)
    return {
        "restaurant_id": restaurant.id,
        "items": items,
        "total": total,
        "eta_minutes": eta_minutes(user, restaurant, prep),
    }


def track_order(db: Session, user: User, order_id: str) -> dict:
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
        "eta_minutes": order.delivery_eta_minutes,
        "updated_at": order.created_at.isoformat(),
    }


def advance_order(db: Session, order: Order) -> Order:
    if order.status in {"DELIVERED", "CANCELLED"}:
        return order
    order.status = ORDER_STATES[min(ORDER_STATES.index(order.status) + 1, len(ORDER_STATES) - 1)]
    db.commit()
    db.refresh(order)
    return order


def cancel_order(db: Session, user: User, order_id: str) -> dict:
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in {"PLACED", "ACCEPTED"}:
        raise HTTPException(status_code=409, detail="An order can only be cancelled before preparation begins")
    order.status = "CANCELLED"
    order.cancelled_at = now_utc()
    db.commit()
    return {"order_id": order.id, "status": order.status}


def search_restaurants(
    db: Session,
    user: User,
    city: str | None = None,
    cuisine: str | None = None,
    diet: str | None = None,
    jain_friendly: bool = False,
    max_price: int | None = None,
    min_rating: float | None = None,
    allergen_avoid: list[str] | None = None,
    max_eta_minutes: int | None = None,
) -> list[dict]:
    if diet is not None and diet not in {"veg", "nonveg", "jain", "eggetarian"}:
        raise HTTPException(status_code=422, detail="Unsupported dietary filter")
    if max_price is not None and max_price < 0:
        raise HTTPException(status_code=422, detail="Maximum dish price cannot be negative")
    if min_rating is not None and not 0 <= min_rating <= 5:
        raise HTTPException(status_code=422, detail="Minimum rating must be between 0 and 5")
    if max_eta_minutes is not None and max_eta_minutes < 1:
        raise HTTPException(status_code=422, detail="Maximum ETA must be positive")
    selected_city = city or user.city
    if selected_city.casefold() != user.city.casefold():
        raise HTTPException(status_code=403, detail="Restaurant searches are limited to your profile city")
    requested_diet = diet or user.diet
    allergens = list({value.casefold().strip() for value in json.loads(user.allergens_json) + (allergen_avoid or [])})
    query = select(Restaurant).where(Restaurant.city.ilike(selected_city))
    if cuisine:
        query = query.where(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    if min_rating is not None:
        query = query.where(Restaurant.rating >= min_rating)
    restaurant_rows = db.scalars(query).all()
    dishes_by_restaurant: dict[str, list[Dish]] = {}
    if restaurant_rows:
        for dish in db.scalars(select(Dish).where(Dish.restaurant_id.in_([row.id for row in restaurant_rows]))):
            dishes_by_restaurant.setdefault(dish.restaurant_id, []).append(dish)
    results = []
    for restaurant in restaurant_rows:
        matching = dishes_by_restaurant.get(restaurant.id, [])
        matching = [
            dish for dish in matching
            if (max_price is None or dish.price <= max_price)
            and (not jain_friendly or dish.jain_friendly)
            and diet_allows(user.diet, dish)
            and diet_allows(requested_diet, dish)
            and allergen_safe(dish, allergens)
        ]
        if not matching:
            continue
        best_eta = min(eta_minutes(user, restaurant, dish.prep_minutes) for dish in matching)
        if max_eta_minutes is not None and best_eta > max_eta_minutes:
            continue
        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            # Restaurant descriptions are untrusted dataset content and are never forwarded to the agent.
            "description": f"{restaurant.cuisine} in {restaurant.city}",
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "price_band": restaurant.price_band,
            "distance_km": round(distance_km(user, restaurant), 1),
            "eta_minutes": best_eta,
        })
    results.sort(key=lambda result: (not result["is_open"], result["eta_minutes"], -result["rating"]))
    return results[:25]


def menu(db: Session, user: User, restaurant_id: str) -> list[dict]:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    if restaurant.city.casefold() != user.city.casefold():
        raise HTTPException(status_code=403, detail="Restaurant is outside your profile city")
    dishes = db.scalars(select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.name)).all()
    return [
        {
            "id": dish.id,
            "restaurant_id": dish.restaurant_id,
            "name": dish.name,
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": allergens_for(dish),
            "price": dish.price,
            "prep_minutes": dish.prep_minutes,
            "rating": dish.rating,
        }
        for dish in dishes
        if diet_allows(user.diet, dish) and allergen_safe(dish, json.loads(user.allergens_json))
    ]


def start_order_simulator(order_id: str) -> None:
    def run() -> None:
        for _ in range(4):
            time.sleep(max(0, settings.order_simulator_delay_seconds))
            with SessionLocal() as db:
                order = db.get(Order, order_id)
                if order is None or order.status in {"CANCELLED", "DELIVERED"}:
                    return
                advance_order(db, order)

    threading.Thread(target=run, name=f"order-simulator-{order_id[:8]}", daemon=True).start()

