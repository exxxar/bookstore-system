import asyncio
import io
import zipfile
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models import User, CustomBookRequest, CustomBookChapter
from app.api.routes.book_assembly import download_assembled_custom_book


def _sample_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    user = User(email="author@example.test", password_hash="test")
    db.add(user)
    db.flush()
    book = CustomBookRequest(
        user_id=user.id, customer_name="Тестовый автор", customer_email=user.email,
        title="Проверочная книга", genre="Фэнтези", style="Сказочный", pages=20,
        prompt="", synopsis="", world_description="", audience="Читатели",
        tone="", themes="", narrator="", ending_preference="", dedication="Посвящение",
        characters_json="[]", chapters_json="[]", illustrations_json="[]",
        sample_e_book=False, full_e_book=True, printed_book=False, price=100,
        status="completed", payment_status="paid",
    )
    db.add(book)
    db.flush()
    db.add(CustomBookChapter(request_id=book.id, chapter_number=1, title="Первая глава",
        outline="", selected_context_json="{}", generated_text="Текст первой главы.",
        edited_text="", image_data_url="", status="approved"))
    db.add(CustomBookChapter(request_id=book.id, chapter_number=2, title="Черновик",
        outline="", selected_context_json="{}", generated_text="Не должно попасть в книгу.",
        edited_text="", image_data_url="", status="draft"))
    db.commit()
    return engine, db, user, book


async def _response_bytes(response):
    return b"".join([chunk async for chunk in response.body_iterator])


def test_completed_book_downloads_pdf():
    engine, db, user, book = _sample_db()
    try:
        response = download_assembled_custom_book(book.id, "pdf", db, user)
        content = asyncio.run(_response_bytes(response))
        assert response.media_type == "application/pdf"
        assert content.startswith(b"%PDF")
    finally:
        db.close()
        engine.dispose()


def test_completed_book_downloads_epub_and_only_approved_chapters():
    engine, db, user, book = _sample_db()
    try:
        response = download_assembled_custom_book(book.id, "epub", db, user)
        content = asyncio.run(_response_bytes(response))
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            assert archive.read("mimetype") == b"application/epub+zip"
            chapter = archive.read("OEBPS/chapter1.xhtml").decode("utf-8")
            assert "Текст первой главы." in chapter
            assert "Не должно попасть в книгу." not in chapter
            assert "OEBPS/nav.xhtml" in archive.namelist()
    finally:
        db.close()
        engine.dispose()


def test_download_rejects_another_customer():
    engine, db, user, book = _sample_db()
    try:
        other = User(email="other@example.test", password_hash="test")
        db.add(other)
        db.commit()
        from fastapi import HTTPException
        try:
            download_assembled_custom_book(book.id, "epub", db, other)
        except HTTPException as exc:
            assert exc.status_code == 403
        else:
            raise AssertionError("Expected access to another user's project to be denied")
    finally:
        db.close()
        engine.dispose()
