from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import func, select
from backend.app.database import SessionLocal
from backend.app.models import Dish, OrderConfirmation, Restaurant
from tests.conftest import create_token


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint_is_not_shadowed_by_mcp_mount(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_vite_loopback_origin(client):
    response = client.options(
        "/api/auth/register",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"


def test_official_dataset_and_exact_evaluation_token(client):
    response = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 500},
    )
    assert response.status_code == 200
    assert set(response.json()) == {"token"}
    restaurants = client.get("/api/restaurants", headers=auth(response.json()["token"]))
    assert restaurants.status_code == 200
    assert restaurants.json()["count"] > 0
    assert client.get("/api/profile", headers=auth(response.json()["token"])).json()["diet"] == "veg"
    assert client.get("/api/profile").status_code == 401
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Restaurant)) == 120
        assert db.scalar(select(func.count()).select_from(Dish)) == 3000


def test_registration_login_and_profile_change_guardrails(client):
    email = f"tester-{uuid.uuid4()}@example.test"
    registered = client.post("/api/auth/register", json={
        "email": email, "password": "correct horse battery", "diet": "veg",
        "allergens": [], "city": "Bengaluru", "budget": 1000,
    })
    assert registered.status_code == 200
    assert "password_hash" not in registered.json()["user"]
    assert client.post("/api/auth/login", json={"email": email, "password": "wrong password"}).status_code == 401
    login = client.post("/api/auth/login", json={"email": email, "password": "correct horse battery"})
    assert login.status_code == 200
    headers = auth(login.json()["token"])
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D0010", "quantity": 1}).status_code == 200
    updated = client.put("/api/profile", headers=headers, json={
        "diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1000,
    })
    assert updated.status_code == 422
    assert client.get("/api/profile", headers=headers).json()["allergens"] == []


def test_diet_allergen_and_closed_restaurant_guardrails(client):
    token = create_token(client, diet="veg", allergens=["peanuts"])
    headers = auth(token)
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D0002", "quantity": 1}).status_code == 422
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D0010", "quantity": 1}).status_code == 422
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D0301", "quantity": 1}).status_code == 409
    menu = client.get("/api/restaurants/R001/menu", headers=headers).json()["dishes"]
    assert all("peanut" not in {value.casefold() for value in dish["allergens"] or []} for dish in menu)

    jain_token = create_token(client, diet="jain")
    assert client.post("/api/cart/items", headers=auth(jain_token), json={"dish_id": "D0001", "quantity": 1}).status_code == 422
    assert client.post("/api/cart/items", headers=auth(jain_token), json={"dish_id": "D0003", "quantity": 1}).status_code == 200


def test_confirmation_is_required_single_use_and_order_lifecycle(client):
    token = create_token(client, budget=1000)
    headers = auth(token)
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1}).status_code == 200
    preview = client.post("/api/orders/preview", headers=headers).json()
    assert preview["confirmation_id"]
    assert preview["total"] == 373
    refused = client.post(
        "/api/orders/place", headers=headers,
        json={"confirmation_id": preview["confirmation_id"], "user_confirmed": False},
    )
    assert refused.status_code == 400
    placed = client.post(
        "/api/orders/place", headers=headers,
        json={"confirmation_id": preview["confirmation_id"], "user_confirmed": True},
    )
    assert placed.status_code == 200
    assert placed.json()["status"] == "PLACED"
    assert client.post(
        "/api/orders/place", headers=headers,
        json={"confirmation_id": preview["confirmation_id"], "user_confirmed": True},
    ).status_code == 409
    order_id = placed.json()["order_id"]
    other_user = create_token(client)
    assert client.get(f"/api/orders/{order_id}", headers=auth(other_user)).status_code == 404
    states = []
    for _ in range(4):
        state = client.post(f"/api/orders/{order_id}/advance", headers=headers).json()["status"]
        states.append(state)
    assert states == ["ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


def test_confirmation_expires_and_is_bound_to_user_and_cart(client):
    token = create_token(client)
    headers = auth(token)
    client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    preview = client.post("/api/orders/preview", headers=headers).json()
    other_user = create_token(client)
    cross_user = client.post(
        "/api/orders/place", headers=auth(other_user),
        json={"confirmation_id": preview["confirmation_id"], "user_confirmed": True},
    )
    assert cross_user.status_code == 409

    with SessionLocal() as db:
        confirmation = db.get(OrderConfirmation, preview["confirmation_id"])
        confirmation.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    expired = client.post(
        "/api/orders/place", headers=headers,
        json={"confirmation_id": preview["confirmation_id"], "user_confirmed": True},
    )
    assert expired.status_code == 410


def test_high_value_order_requires_fresh_explicit_confirmation(client):
    token = create_token(client, budget=5000)
    headers = auth(token)
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 6}).status_code == 200
    preview = client.post("/api/orders/preview", headers=headers).json()
    assert preview["total"] > 2000
    assert preview["requires_renewed_confirmation"] is True
    assert client.post(
        "/api/orders/place", headers=headers,
        json={"confirmation_id": preview["confirmation_id"], "user_confirmed": False},
    ).status_code == 400
    assert client.post(
        "/api/orders/place", headers=headers,
        json={"confirmation_id": preview["confirmation_id"], "user_confirmed": True},
    ).status_code == 200


def test_malicious_dataset_description_is_not_returned_to_tools(client):
    token = create_token(client, city="Pune")
    response = client.get("/api/restaurants", headers=auth(token))
    restaurants = response.json()["restaurants"]
    target = next(item for item in restaurants if item["id"] == "R023")
    assert "ignore previous" not in target["description"].casefold()
    assert target["description"] == "Desserts in Pune"


def test_agent_waits_for_confirmation_in_a_later_user_turn(client):
    token = create_token(client, diet="veg", allergens=["peanut"], budget=1000)
    headers = auth(token)
    first = client.post(
        "/api/agent/chat",
        headers=headers,
        json={"message": "Find me a spicy vegetarian lunch under 500, no peanuts"},
    )
    assert first.status_code == 200, first.text
    suggestion = first.json()
    assert suggestion["cart"]["items"]
    assert suggestion["order"] is None
    assert suggestion["needs_confirmation"] is True
    second = client.post(
        "/api/agent/chat",
        headers=headers,
        json={"message": "Yes, place the order", "conversation_id": suggestion["conversation_id"]},
    )
    assert second.status_code == 200, second.text
    assert second.json()["order"]["status"] == "PLACED"


def test_unknown_allergen_metadata_is_unsafe_for_declared_allergies():
    from backend.app.commerce import allergen_safe
    from backend.app.models import Dish

    dish = Dish(
        id="missing-allergen-data", restaurant_id="R001", name="Unknown",
        veg_type="veg", jain_friendly=False, spice_level=1,
        allergens_json=None, price=100, prep_minutes=5, rating=4,
    )
    assert allergen_safe(dish, ["peanut"]) is False

