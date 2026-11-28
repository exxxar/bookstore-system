from datetime import datetime
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base

class CustomBookChapter(Base):
    __tablename__ = "custom_book_chapters"
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("custom_book_requests.id", ondelete="CASCADE"), index=True)
    chapter_number: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(300), default="")
    outline: Mapped[str] = mapped_column(Text, default="")
    selected_context_json: Mapped[str] = mapped_column(Text, default="{}")
    text_prompt: Mapped[str] = mapped_column(Text, default="")
    generated_text: Mapped[str] = mapped_column(Text, default="")
    edited_text: Mapped[str] = mapped_column(Text, default="")
    text_model: Mapped[str] = mapped_column(String(200), default="")
    image_prompt: Mapped[str] = mapped_column(Text, default="")
    image_data_url: Mapped[str] = mapped_column(Text, default="")
    image_model: Mapped[str] = mapped_column(String(200), default="")
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    moderation_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
