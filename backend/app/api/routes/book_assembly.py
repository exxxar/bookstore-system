"""On-demand assembly of completed custom books into PDF and EPUB."""
import base64
import html
import io
import json
import re
import zipfile
from urllib.parse import quote
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import CustomBookRequest, CustomBookChapter, User
from app.api.deps import get_current_user

router = APIRouter(tags=["book-assembly"])


def _image_data(value):
    if not isinstance(value, str) or not value.startswith("data:image/"):
        return None
    try:
        header, encoded = value.split(",", 1)
        mime = header.split(";")[0].split(":", 1)[1]
        raw = base64.b64decode(encoded, validate=False)
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}.get(mime, "png")
        return mime, raw, ext
    except Exception:
        return None


def _safe_filename(title):
    return re.sub(r"[^\w\-]+", "_", title, flags=re.UNICODE).strip("_") or "book"


def _paragraphs(text):
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").strip()) if p.strip()]


@router.get("/custom-books/{request_id}/download")
def download_assembled_custom_book(
    request_id: int,
    format: str = "pdf",
    chapter_order: str = "",
    title_override: str = "",
    dedication_override: str = "",
    cover_style: str = "classic",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if format not in {"pdf", "epub"}:
        raise HTTPException(400, "Поддерживаются форматы PDF и EPUB")
    book = db.query(CustomBookRequest).filter_by(id=request_id).first()
    if not book:
        raise HTTPException(404, "Проект книги не найден")
    if book.user_id != user.id:
        raise HTTPException(403, "Нет доступа к этому проекту")
    if book.status != "completed":
        raise HTTPException(409, "Книга ещё не завершена и не собрана")
    chapters = db.query(CustomBookChapter).filter_by(request_id=request_id, status="approved").order_by(
        CustomBookChapter.chapter_number, CustomBookChapter.id
    ).all()
    chapters = [c for c in chapters if (c.edited_text or c.generated_text or "").strip()]
    if chapter_order:
        try:
            requested_ids = [int(x) for x in chapter_order.split(",") if x.strip()]
            rank = {chapter_id: idx for idx, chapter_id in enumerate(requested_ids)}
            chapters.sort(key=lambda c: (rank.get(c.id, len(rank) + c.chapter_number), c.chapter_number, c.id))
        except ValueError:
            raise HTTPException(400, "Некорректный порядок глав")
    if not chapters:
        raise HTTPException(409, "В книге пока нет утверждённых глав с текстом")

    cover = None
    try:
        illustrations = json.loads(book.illustrations_json or "[]")
        for item in illustrations:
            if isinstance(item, dict):
                cover = _image_data(item.get("data_url") or item.get("image_data_url") or item.get("url"))
                if cover:
                    break
    except Exception:
        pass
    if not cover:
        for chapter in chapters:
            cover = _image_data(chapter.image_data_url)
            if cover:
                break

    title = (title_override or book.title or "Авторская книга").strip()
    filename = _safe_filename(title)
    dedication = (dedication_override if dedication_override is not None else book.dedication or "").strip()
    theme_palette = {"classic": ("#24394a", "#8a8177"), "modern": ("#17344B", "#2F8C76"), "fantasy": ("#55366f", "#bd8c43"), "minimal": ("#222222", "#777777")}
    theme_color, theme_muted = theme_palette.get(cover_style, theme_palette["classic"])

    if format == "pdf":
        try:
            from reportlab.lib import pagesizes, colors
            from reportlab.lib.units import mm
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image as RLImage
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            import os

            font_candidates = [
                str(__import__("pathlib").Path(__file__).resolve().parents[2] / "assets" / "DejaVuSans.ttf"),
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/ARIAL.TTF",
            ]
            font_path = next((path for path in font_candidates if os.path.exists(path)), None)
            font_name = "Helvetica"
            if font_path:
                try:
                    pdfmetrics.registerFont(TTFont("BookUnicode", font_path))
                    font_name = "BookUnicode"
                except Exception:
                    pass
            output = io.BytesIO()
            doc = SimpleDocTemplate(output, pagesize=pagesizes.A5, rightMargin=18*mm, leftMargin=18*mm,
                                  topMargin=20*mm, bottomMargin=20*mm, title=title,
                                  author=book.customer_name or "")
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle("BookTitle", parent=styles["Title"], fontName=font_name,
                fontSize=25, leading=31, alignment=TA_CENTER, textColor=colors.HexColor(theme_color), spaceAfter=16)
            chapter_style = ParagraphStyle("Chapter", parent=styles["Heading1"], fontName=font_name,
                fontSize=18, leading=24, alignment=TA_CENTER, textColor=colors.HexColor(theme_color), spaceAfter=18)
            body_style = ParagraphStyle("BookBody", parent=styles["BodyText"], fontName=font_name,
                fontSize=10.5, leading=17, alignment=TA_JUSTIFY, spaceAfter=8, firstLineIndent=5*mm)
            small_style = ParagraphStyle("BookSmall", parent=styles["Normal"], fontName=font_name,
                fontSize=10, leading=15, alignment=TA_CENTER, textColor=colors.HexColor(theme_muted))
            story = []
            if cover:
                cover_image = RLImage(io.BytesIO(cover[1]), width=105*mm, height=148*mm, kind="proportional")
                cover_image.hAlign = "CENTER"
                story.extend([cover_image, Spacer(1, 10*mm)])
            story.extend([Paragraph(html.escape(title), title_style), Spacer(1, 6*mm)])
            if book.customer_name:
                story.append(Paragraph("Автор: " + html.escape(book.customer_name), small_style))
            if book.genre:
                story.append(Paragraph(html.escape(book.genre), small_style))
            if dedication:
                story.extend([Spacer(1, 20*mm), Paragraph(html.escape(dedication).replace("\n", "<br/>"), small_style)])
            story.append(PageBreak())
            story.append(Paragraph("Содержание", chapter_style))
            for chapter in chapters:
                story.append(Paragraph(html.escape(f"Глава {chapter.chapter_number}. {chapter.title or 'Без названия'}"), body_style))
            story.append(PageBreak())
            for index, chapter in enumerate(chapters):
                story.append(Paragraph(html.escape(chapter.title or f"Глава {chapter.chapter_number}"), chapter_style))
                for para in _paragraphs(chapter.edited_text or chapter.generated_text):
                    story.append(Paragraph(html.escape(para).replace("\n", "<br/>"), body_style))
                chapter_image = _image_data(chapter.image_data_url)
                if chapter_image:
                    try:
                        story.extend([Spacer(1, 5*mm), RLImage(io.BytesIO(chapter_image[1]), width=110*mm,
                            height=75*mm, kind="proportional"), Spacer(1, 5*mm)])
                    except Exception:
                        pass
                if index < len(chapters)-1:
                    story.append(PageBreak())
            def draw_page_number(canvas, document):
                canvas.saveState()
                canvas.setFont(font_name, 8)
                canvas.setFillColor(colors.HexColor("#8a8177"))
                canvas.drawCentredString(pagesizes.A5[0] / 2, 10*mm, str(document.page))
                canvas.restoreState()
            doc.build(story, onFirstPage=draw_page_number, onLaterPages=draw_page_number)
            output.seek(0)
            headers = {"Content-Disposition": f'attachment; filename="book.pdf"; filename*=UTF-8\'\'{quote(filename + ".pdf")}'}
            return StreamingResponse(output, media_type="application/pdf", headers=headers)
        except Exception as exc:
            raise HTTPException(500, "Не удалось собрать PDF: " + str(exc))

    # EPUB 3: package structure, navigation, metadata, chapter XHTML, CSS, images.
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        archive.writestr("META-INF/container.xml", '<?xml version="1.0" encoding="UTF-8"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        manifest, spine, nav = [], [], []
        cover_xhtml = ""
        if cover:
            cover_href = f"images/cover.{cover[2]}"
            archive.writestr("OEBPS/" + cover_href, cover[1])
            manifest.append(f'<item id="cover-image" href="{cover_href}" media-type="{cover[0]}" properties="cover-image"/>')
            cover_xhtml = f'<figure><img src="{cover_href}" alt="Обложка"/></figure>'
        author_xhtml = f'<p class="author">Автор: {html.escape(book.customer_name)}</p>' if book.customer_name else ""
        dedication_xhtml = f'<p class="dedication">{html.escape(dedication).replace(chr(10), "<br/>")}</p>' if dedication else ""
        intro = f'<?xml version="1.0" encoding="UTF-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>{html.escape(title)}</title><link rel="stylesheet" href="style.css"/></head><body><h1>{html.escape(title)}</h1>{author_xhtml}{dedication_xhtml}{cover_xhtml}</body></html>'
        archive.writestr("OEBPS/intro.xhtml", intro)
        manifest.append('<item id="intro" href="intro.xhtml" media-type="application/xhtml+xml"/>')
        spine.append('<itemref idref="intro"/>')
        nav.append(f'<li><a href="intro.xhtml">{html.escape(title)}</a></li>')
        for index, chapter in enumerate(chapters, 1):
            chapter_file = f"chapter{index}.xhtml"
            heading = html.escape(chapter.title or f"Глава {chapter.chapter_number}")
            paragraphs = "".join(f'<p>{html.escape(para).replace(chr(10), "<br/>")}</p>' for para in _paragraphs(chapter.edited_text or chapter.generated_text))
            image_block = ""
            chapter_image = _image_data(chapter.image_data_url)
            if chapter_image:
                image_href = f"images/chapter{index}.{chapter_image[2]}"
                archive.writestr("OEBPS/" + image_href, chapter_image[1])
                manifest.append(f'<item id="img{index}" href="{image_href}" media-type="{chapter_image[0]}"/>')
                image_block = f'<figure><img src="{image_href}" alt="Иллюстрация к главе"/></figure>'
            chapter_content = f'<?xml version="1.0" encoding="UTF-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>{heading}</title><link rel="stylesheet" href="style.css"/></head><body><h1>{heading}</h1>{paragraphs}{image_block}</body></html>'
            archive.writestr("OEBPS/" + chapter_file, chapter_content)
            manifest.append(f'<item id="chapter{index}" href="{chapter_file}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="chapter{index}"/>')
            nav.append(f'<li><a href="{chapter_file}">{heading}</a></li>')
        nav_xhtml = '<?xml version="1.0" encoding="UTF-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Содержание</title></head><body><nav epub:type="toc"><h1>Содержание</h1><ol>' + "".join(nav) + '</ol></nav></body></html>'
        archive.writestr("OEBPS/nav.xhtml", nav_xhtml)
        manifest.append('<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
        archive.writestr("OEBPS/style.css", f"body{{font-family:serif;line-height:1.65;margin:5%;}}h1{{text-align:center;margin:2em 0;color:{theme_color};}}p{{text-indent:1.2em;text-align:justify;}}img{{max-width:100%;height:auto;}}figure{{text-align:center}}.author,.dedication{{text-align:center;text-indent:0;color:{theme_muted};}}")
        manifest.append('<item id="css" href="style.css" media-type="text/css"/>')
        identifier = f"urn:bookstore:custom-book:{book.id}"
        modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        opf = f'<?xml version="1.0" encoding="UTF-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="book-id">{identifier}</dc:identifier><dc:title>{html.escape(title)}</dc:title><dc:language>ru</dc:language><dc:creator>{html.escape(book.customer_name or "Автор")}</dc:creator><meta property="dcterms:modified">{modified}</meta></metadata><manifest>{"".join(manifest)}</manifest><spine>{"".join(spine)}</spine></package>'
        archive.writestr("OEBPS/content.opf", opf)
    output.seek(0)
    headers = {"Content-Disposition": f'attachment; filename="book.epub"; filename*=UTF-8\'\'{quote(filename + ".epub")}'}
    return StreamingResponse(output, media_type="application/epub+zip", headers=headers)
