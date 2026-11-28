from datetime import datetime
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class CustomBookRequest(Base):
    __tablename__ = "custom_book_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    customer_name: Mapped[str] = mapped_column(String(160), default="")
    customer_email: Mapped[str] = mapped_column(String(255), default="")
    title: Mapped[str] = mapped_column(String(300))
    genre: Mapped[str] = mapped_column(String(120))
    style: Mapped[str] = mapped_column(String(120))
    inspiration_book: Mapped[str | None] = mapped_column(String(300), nullable=True)
    pages: Mapped[int] = mapped_column(Integer)
    prompt: Mapped[str] = mapped_column(Text, default="")
    synopsis: Mapped[str] = mapped_column(Text, default="")
    world_description: Mapped[str] = mapped_column(Text, default="")
    audience: Mapped[str] = mapped_column(String(160), default="Для широкого круга читателей")
    tone: Mapped[str] = mapped_column(String(160), default="")
    themes: Mapped[str] = mapped_column(Text, default="")
    narrator: Mapped[str] = mapped_column(String(160), default="")
    ending_preference: Mapped[str] = mapped_column(String(160), default="")
    dedication: Mapped[str] = mapped_column(Text, default="")
    characters_json: Mapped[str] = mapped_column(Text, default="[]")
    chapters_json: Mapped[str] = mapped_column(Text, default="[]")
    admin_notes: Mapped[str] = mapped_column(Text, default="")
    customer_message: Mapped[str] = mapped_column(Text, default="")
    illustrations_json: Mapped[str] = mapped_column(Text, default="[]")
    sample_e_book: Mapped[bool] = mapped_column(default=False)
    full_e_book: Mapped[bool] = mapped_column(default=False)
    printed_book: Mapped[bool] = mapped_column(default=False)
    price: Mapped[float] = mapped_column(Numeric(12,2), default=0)
    status: Mapped[str] = mapped_column(String(30), default="new", index=True)
    payment_status: Mapped[str] = mapped_column(String(30), default="unpaid")
    payment_method: Mapped[str] = mapped_column(String(30), default="demo_online")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class FeedbackMessage(Base):
    __tablename__ = "feedback_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(255))
    subject: Mapped[str] = mapped_column(String(200), default="Обратная связь")
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="new", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class CustomBookMessage(Base):
    __tablename__ = "custom_book_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("custom_book_requests.id", ondelete="CASCADE"), index=True)
    author_type: Mapped[str] = mapped_column(String(20), default="customer", index=True)
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
