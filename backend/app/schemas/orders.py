from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict, model_validator

class CartAdd(BaseModel):
    book_id: int
    quantity: int = Field(default=1, ge=1, le=99)
class CartUpdate(BaseModel):
    quantity: int = Field(ge=1, le=99)
class CartBook(BaseModel):
    id: int
    title: str
    isbn: str | None
    cover_url: str | None
    price: Decimal
    stock_quantity: int
    is_active: bool
    model_config = ConfigDict(from_attributes=True)
class CartItemRead(BaseModel):
    id: int
    book_id: int
    quantity: int
    book: CartBook
    line_total: Decimal
class CartRead(BaseModel):
    items: list[CartItemRead]
    item_count: int
    subtotal: Decimal
class CheckoutRequest(BaseModel):
    customer_name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=5, max_length=40)
    email: str = Field(max_length=255)
    delivery_address: str = Field(min_length=5, max_length=2000)
    comment: str | None = Field(default=None, max_length=2000)
    payment_method: str = Field(default="upon_receipt", pattern="^(upon_receipt|online_placeholder)$")
    delivery_method: str = Field(default="courier", pattern="^(courier|pickup)$")
    pickup_point_id: int | None = Field(default=None, ge=1)
    promo_code: str | None = Field(default=None, max_length=50)
    delivery_fee: Decimal = Field(default=Decimal("0.00"), ge=0, le=100000)
    delivery_distance_km: Decimal | None = Field(default=None, ge=0, le=100000)
    delivery_latitude: float | None = Field(default=None, ge=-90, le=90)
    delivery_longitude: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def validate_delivery_coordinates(self):
        if (self.delivery_latitude is None) != (self.delivery_longitude is None):
            raise ValueError("Delivery latitude and longitude must be provided together")
        if self.delivery_method == "pickup" and self.delivery_distance_km is not None:
            raise ValueError("Pickup cannot include a delivery distance")
        return self
class OrderItemRead(BaseModel):
    id: int
    book_id: int | None
    title_snapshot: str
    isbn_snapshot: str | None
    price_snapshot: Decimal
    quantity: int
    line_total: Decimal
    model_config = ConfigDict(from_attributes=True)
class OrderRead(BaseModel):
    id: int
    order_number: str
    user_id: int
    status: str
    subtotal: Decimal
    total: Decimal
    delivery_method: str = "courier"
    pickup_point_id: int | None = None
    delivery_fee: Decimal = Decimal("0.00")
    delivery_distance_km: Decimal | None = None
    delivery_duration_minutes: int | None = None
    delivery_route_geometry: str | None = None
    delivery_route_source: str | None = None
    delivery_zone_name: str | None = None
    delivery_latitude: float | None = None
    delivery_longitude: float | None = None
    delivery_origin_latitude: float | None = None
    delivery_origin_longitude: float | None = None
    discount_amount: Decimal = Decimal("0.00")
    promotion_code: str | None = None
    customer_name: str
    phone: str
    email: str
    delivery_address: str
    comment: str | None
    payment_method: str
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemRead]
    model_config = ConfigDict(from_attributes=True)
class OrderStatusUpdate(BaseModel):
    status: str = Field(pattern="^(confirmed|processing|shipped|completed|cancelled)$")
