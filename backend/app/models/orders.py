from datetime import datetime
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "book_id", name="uq_cart_user_book"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    book: Mapped["Book"] = relationship()

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_number: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="new", index=True)
    delivery_method: Mapped[str] = mapped_column(String(20), default="courier")
    pickup_point_id: Mapped[int | None] = mapped_column(ForeignKey("pickup_points.id", ondelete="SET NULL"), nullable=True)
    subtotal: Mapped[float] = mapped_column(Numeric(12, 2))
    total: Mapped[float] = mapped_column(Numeric(12, 2))
    delivery_fee: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    delivery_distance_km: Mapped[float | None] = mapped_column(Numeric(10, 3), nullable=True)
    delivery_duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    delivery_route_geometry: Mapped[str | None] = mapped_column(Text, nullable=True)
    delivery_route_source: Mapped[str | None] = mapped_column(String(20), nullable=True)
    delivery_zone_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    delivery_latitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    delivery_longitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    delivery_origin_latitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    delivery_origin_longitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    delivery_confirmation_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    discount_amount: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    promotion_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    customer_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(40))
    email: Mapped[str] = mapped_column(String(255))
    delivery_address: Mapped[str] = mapped_column(Text)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    payment_method: Mapped[str] = mapped_column(String(30), default="upon_receipt")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    user: Mapped["User"] = relationship()

class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    book_id: Mapped[int | None] = mapped_column(ForeignKey("books.id", ondelete="SET NULL"), nullable=True)
    title_snapshot: Mapped[str] = mapped_column(String(300))
    isbn_snapshot: Mapped[str | None] = mapped_column(String(20), nullable=True)
    price_snapshot: Mapped[float] = mapped_column(Numeric(10, 2))
    quantity: Mapped[int] = mapped_column(Integer)
    line_total: Mapped[float] = mapped_column(Numeric(12, 2))
    order: Mapped[Order] = relationship(back_populates="items")
    book: Mapped["Book | None"] = relationship()
