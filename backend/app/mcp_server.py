import contextvars
import json
from typing import Any

from fastapi import HTTPException
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import commerce
from .config import settings
from .database import SessionLocal
from .models import User
from .security import decode_access_token
from .schemas import (
    CancelOrderResult,
    CartResult,
    Diet,
    MenuResult,
    OrderOutput,
    PlaceOrderToolInput,
    PreviewOutput,
    SearchRestaurantsResult,
    TrackOrderResult,
)

authenticated_user_id: contextvars.ContextVar[int | None] = contextvars.ContextVar("mcp_user_id", default=None)
mcp = FastMCP(
    "Twiggy Genie",
    stateless_http=True,
    json_response=True,
    streamable_http_path="/mcp",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=settings.mcp_hosts,
        allowed_origins=settings.mcp_origins,
    ),
)


def _identity(db: Session) -> tuple[int, User]:
    user_id = authenticated_user_id.get()
    if user_id is None:
        raise PermissionError("MCP bearer authentication is required")
    user = db.get(User, user_id)
    if user is None:
        raise PermissionError("Authenticated user no longer exists")
    return user_id, user


def _result(model: type[BaseModel], value: Any) -> BaseModel:
    return model.model_validate(value)


@mcp.tool()
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    diet: Diet | None = None,
    jain_friendly: bool = False,
    max_price: int | None = None,
    min_rating: float | None = None,
    allergen_avoid: list[str] | None = None,
    max_eta_minutes: int | None = None,
) -> SearchRestaurantsResult:
    """Find nearby restaurants with dishes that satisfy the user's diet and allergen profile."""
    with SessionLocal() as db:
        _, user = _identity(db)
        results = commerce.search_restaurants(
            db, user, city, cuisine, diet, jain_friendly, max_price,
            min_rating, allergen_avoid, max_eta_minutes,
        )
        return _result(SearchRestaurantsResult, {"restaurants": results, "count": len(results)})


@mcp.tool()
def get_menu(restaurant_id: str) -> MenuResult:
    """Get only dishes allowed by the authenticated user's dietary and allergen rules."""
    with SessionLocal() as db:
        _, user = _identity(db)
        dishes = commerce.menu(db, user, restaurant_id)
        return _result(MenuResult, {"restaurant_id": restaurant_id, "dishes": dishes})


@mcp.tool()
def add_to_cart(dish_id: str, quantity: int = 1) -> CartResult:
    """Add a safe dish to the authenticated user's single-restaurant cart."""
    with SessionLocal() as db:
        _, user = _identity(db)
        result = commerce.add_to_cart(db, user, dish_id, quantity)
        return _result(CartResult, result)


@mcp.tool()
def view_cart() -> CartResult:
    """View the authenticated user's current cart."""
    with SessionLocal() as db:
        _, user = _identity(db)
        return _result(CartResult, commerce.cart_payload(db, user))


@mcp.tool()
def preview_order() -> PreviewOutput:
    """Calculate delivery and create a short-lived, single-use order confirmation."""
    with SessionLocal() as db:
        _, user = _identity(db)
        return _result(PreviewOutput, commerce.preview_order(db, user))


@mcp.tool()
def place_order(confirmation_id: str, user_confirmed: bool) -> OrderOutput:
    """Place an order only after explicit user confirmation and a valid preview."""
    with SessionLocal() as db:
        _, user = _identity(db)
        result = commerce.place_order(db, user, confirmation_id, user_confirmed)
        commerce.start_order_simulator(result["order_id"])
        return _result(OrderOutput, result)


@mcp.tool()
def track_order(order_id: str) -> TrackOrderResult:
    """Track an order belonging to the authenticated user."""
    with SessionLocal() as db:
        _, user = _identity(db)
        return _result(TrackOrderResult, commerce.track_order(db, user, order_id))


@mcp.tool()
def cancel_order(order_id: str) -> CancelOrderResult:
    """Cancel the authenticated user's order before preparation starts."""
    with SessionLocal() as db:
        _, user = _identity(db)
        return _result(CancelOrderResult, commerce.cancel_order(db, user, order_id))


TOOL_FUNCTIONS = {
    "search_restaurants": search_restaurants,
    "get_menu": get_menu,
    "add_to_cart": add_to_cart,
    "view_cart": view_cart,
    "preview_order": preview_order,
    "place_order": place_order,
    "track_order": track_order,
    "cancel_order": cancel_order,
}


class BearerAuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if scope.get("path", "").rstrip("/") != "/mcp":
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode("latin-1")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            await self._unauthorized(send)
            return
        try:
            user_id = decode_access_token(token)
        except HTTPException:
            await self._unauthorized(send)
            return
        db = SessionLocal()
        try:
            if db.get(User, user_id) is None:
                await self._unauthorized(send)
                return
        finally:
            db.close()
        context_token = authenticated_user_id.set(user_id)
        try:
            await self.app(scope, receive, send)
        finally:
            authenticated_user_id.reset(context_token)

    @staticmethod
    async def _unauthorized(send):
        body = json.dumps({"error": "Valid bearer token required"}).encode()
        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body})


def mcp_authenticated_app():
    return BearerAuthMiddleware(mcp.streamable_http_app())


def execute_tool(name: str, arguments: dict, user_id: int) -> Any:
    """Invoke the same typed handlers registered with the official MCP server."""
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown MCP tool: {name}")
    token = authenticated_user_id.set(user_id)
    try:
        return TOOL_FUNCTIONS[name](**arguments)
    finally:
        authenticated_user_id.reset(token)


def as_dict(value: Any) -> dict:
    return value.model_dump(mode="json") if isinstance(value, BaseModel) else value

