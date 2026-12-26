from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Diet = Literal["veg", "nonveg", "jain", "eggetarian"]


class ProfileInput(BaseModel):
    diet: Diet = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(default="Bengaluru", min_length=1, max_length=80)
    address: str = Field(default="", max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    budget: int = Field(default=500, ge=1, le=100000)


class RegisterInput(ProfileInput):
    email: str
    password: str = Field(min_length=8, max_length=128)


class LoginInput(BaseModel):
    email: str
    password: str


class UserOutput(BaseModel):
    id: int
    email: str
    diet: str
    allergens: list[str]
    city: str
    address: str
    budget: int


class TokenOutput(BaseModel):
    token: str


class RestaurantOutput(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    rating: float
    is_open: bool
    price_band: int
    distance_km: float
    eta_minutes: int
    model_config = ConfigDict(from_attributes=True)


class DishOutput(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str] | None
    price: int
    prep_minutes: int
    rating: float


class CartItemOutput(BaseModel):
    dish_id: str
    name: str
    restaurant_id: str
    quantity: int
    unit_price: int
    line_total: int


class CartOutput(BaseModel):
    items: list[CartItemOutput]
    subtotal: int
    budget: int
    restaurant_id: str | None


class CartMutation(BaseModel):
    dish_id: str
    quantity: int = Field(ge=1, le=20)


class CartQuantityInput(BaseModel):
    quantity: int = Field(ge=0, le=20)


class PreviewOutput(BaseModel):
    confirmation_id: str
    items: list[CartItemOutput]
    subtotal: int
    delivery_fee: int
    total: int
    eta_minutes: int
    expires_in_seconds: int
    requires_explicit_confirmation: bool = True
    requires_renewed_confirmation: bool


class PlaceOrderInput(BaseModel):
    confirmation_id: str
    user_confirmed: bool


class OrderOutput(BaseModel):
    order_id: str
    status: str
    total: int
    eta_minutes: int
    restaurant_id: str
    items: list[CartItemOutput]


class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None


class ChatOutput(BaseModel):
    conversation_id: str
    response: str
    tool_trace: list[dict]
    cart: CartOutput | None = None
    order: OrderOutput | None = None
    needs_confirmation: bool = False


class SearchRestaurantsInput(BaseModel):
    city: str
    cuisine: str | None = None
    diet: Diet | None = None
    jain_friendly: bool = False
    max_price: int | None = Field(default=None, ge=0)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    allergen_avoid: list[str] = Field(default_factory=list)
    max_eta_minutes: int | None = Field(default=None, ge=1)


class SearchRestaurantsResult(BaseModel):
    restaurants: list[RestaurantOutput]
    count: int


class MenuInput(BaseModel):
    restaurant_id: str


class MenuResult(BaseModel):
    restaurant_id: str
    dishes: list[DishOutput]


class AddToCartInput(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=0, le=20)


class CartResult(CartOutput):
    pass


class PreviewOrderInput(BaseModel):
    pass


class PlaceOrderToolInput(BaseModel):
    confirmation_id: str
    user_confirmed: bool


class TrackOrderInput(BaseModel):
    order_id: str


class TrackOrderResult(BaseModel):
    order_id: str
    status: str
    total: int
    eta_minutes: int
    updated_at: str


class CancelOrderInput(BaseModel):
    order_id: str


class CancelOrderResult(BaseModel):
    order_id: str
    status: str

