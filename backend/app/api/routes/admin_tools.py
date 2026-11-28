from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import sqlite3
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.session import get_db, engine
from app.models import User, Order, OrderItem, AuditLog, StoreSetting
from app.api.deps import require_roles

router=APIRouter(prefix="/admin", tags=["admin-tools"])
ADMIN=Depends(require_roles("admin"))

@router.get("/audit")
def audit_list(page:int=Query(1,ge=1),page_size:int=Query(50,ge=1,le=200),action:str|None=None,db:Session=Depends(get_db),_:User=ADMIN):
    q=db.query(AuditLog)
    if action: q=q.filter(AuditLog.action==action)
    total=q.count(); rows=q.order_by(AuditLog.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"items":[{"id":x.id,"user_id":x.user_id,"user_email":x.user_email,"action":x.action,"endpoint":x.endpoint,"status_code":x.status_code,"details":x.details,"created_at":x.created_at} for x in rows],"total":total,"page":page,"page_size":page_size,"pages":(total+page_size-1)//page_size}

DEFAULT_SETTINGS={"store_name":"Книжный магазин","store_email":"","store_phone":"","store_address":"","delivery_text":"","payment_text":"","currency":"RUB","maintenance_mode":"false"}
@router.get("/settings")
def get_settings(db:Session=Depends(get_db),_:User=ADMIN):
    rows={r.key:r.value for r in db.query(StoreSetting).all()}
    return {**DEFAULT_SETTINGS,**rows}
@router.put("/settings")
def save_settings(payload:dict,db:Session=Depends(get_db),admin:User=ADMIN):
    allowed=set(DEFAULT_SETTINGS)
    unknown=set(payload)-allowed
    if unknown: raise HTTPException(400,detail=f"Unknown settings: {', '.join(sorted(unknown))}")
    for key,value in payload.items():
        row=db.query(StoreSetting).filter(StoreSetting.key==key).first()
        if row: row.value=str(value)
        else: db.add(StoreSetting(key=key,value=str(value)))
    db.commit(); return get_settings(db,admin)

@router.get("/reports/sales")
def sales_report(from_date:datetime|None=None,to_date:datetime|None=None,db:Session=Depends(get_db),_:User=ADMIN):
    q=db.query(Order).filter(Order.status.in_(["completed","shipped"]))
    if from_date:q=q.filter(Order.created_at>=from_date)
    if to_date:q=q.filter(Order.created_at<=to_date)
    rows=q.order_by(Order.created_at.asc()).all()
    daily={}
    for order in rows:
        key=order.created_at.strftime("%Y-%m-%d")
        daily.setdefault(key,{"date":key,"orders":0,"revenue":0.0})
        daily[key]["orders"]+=1;daily[key]["revenue"]+=float(order.total or 0)
    total=sum(float(o.total or 0) for o in rows)
    itemq=db.query(OrderItem.title_snapshot,func.sum(OrderItem.quantity),func.sum(OrderItem.line_total)).join(Order).filter(Order.status.in_(["completed","shipped"]))
    if from_date:itemq=itemq.filter(Order.created_at>=from_date)
    if to_date:itemq=itemq.filter(Order.created_at<=to_date)
    top=itemq.group_by(OrderItem.title_snapshot).order_by(func.sum(OrderItem.quantity).desc()).limit(20).all()
    return {"orders_count":len(rows),"revenue":round(total,2),"average_check":round(total/len(rows),2) if rows else 0,"daily":list(daily.values()),"top_books":[{"title":x[0],"quantity":int(x[1] or 0),"revenue":float(x[2] or 0)} for x in top]}

@router.get("/backup")
def database_backup(_:User=ADMIN):
    if not engine.url.drivername.startswith("sqlite"):
        raise HTTPException(501,detail="Automatic file backup is currently supported only for SQLite databases")
    db_path=Path(engine.url.database or "")
    if not db_path.exists(): raise HTTPException(404,detail="Database file not found")
    temp=Path(tempfile.gettempdir())/f"bookstore_backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.sqlite3"
    source=sqlite3.connect(str(db_path))
    target=sqlite3.connect(str(temp))
    try:
        source.backup(target)
    finally:
        target.close(); source.close()
    return FileResponse(temp,filename=temp.name,media_type="application/octet-stream")

# Stage 3.4: catalog import, bulk pricing, XLSX reports and safe restore.
import csv
import io
import re
from decimal import Decimal, InvalidOperation
from fastapi import UploadFile, File
from fastapi.responses import StreamingResponse
from app.models import Book, Author, Category, Publisher
from app.models.catalog import StockMovement


def _split_names(value: str | None):
    return [x.strip() for x in re.split(r"[,;|]", value or "") if x.strip()]


def _find_or_create_author(db, name: str):
    normalized = name.casefold().strip()
    item = db.query(Author).all()
    for row in item:
        if row.full_name.casefold().strip() == normalized:
            return row
    row = Author(full_name=name.strip()); db.add(row); db.flush(); return row


def _find_or_create_category(db, name: str):
    normalized = name.casefold().strip()
    for row in db.query(Category).all():
        if row.name.casefold().strip() == normalized:
            return row
    slug_base = re.sub(r"[^a-z0-9а-яё]+", "-", normalized).strip("-") or "category"
    slug = slug_base; n = 2
    while db.query(Category).filter(Category.slug == slug).first():
        slug = f"{slug_base}-{n}"; n += 1
    row = Category(name=name.strip(), slug=slug); db.add(row); db.flush(); return row


def _find_or_create_publisher(db, name: str):
    normalized = name.casefold().strip()
    for row in db.query(Publisher).all():
        if row.name.casefold().strip() == normalized:
            return row
    row = Publisher(name=name.strip()); db.add(row); db.flush(); return row


@router.post("/catalog/import-csv")
def import_catalog_csv(file: UploadFile = File(...), db: Session = Depends(get_db), admin: User = ADMIN):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, detail="Загрузите файл CSV")
    raw = file.file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1251", errors="replace")
    sample = text[:2048]
    try: dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
    except csv.Error: dialect = csv.excel; dialect.delimiter = ";" if ";" in sample else ","
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    if not reader.fieldnames:
        raise HTTPException(400, detail="CSV должен содержать заголовки")
    aliases = {"название":"title", "книга":"title", "isbn":"isbn", "цена":"price", "остаток":"stock_quantity", "количество":"stock_quantity", "автор":"authors", "авторы":"authors", "категория":"categories", "категории":"categories", "издательство":"publisher", "описание":"description", "год":"publication_year", "страниц":"pages", "язык":"language", "обложка":"cover_url"}
    records=[]; errors=[]; created=0; updated=0; skipped=0
    for line_no,row in enumerate(reader, start=2):
        data={aliases.get((k or "").strip().lower(),(k or "").strip().lower()): (v or "").strip() for k,v in row.items()}
        title=data.get("title")
        if not title:
            skipped+=1; errors.append({"line":line_no,"error":"Не заполнено название"}); continue
        isbn=data.get("isbn") or None
        existing=None
        if isbn: existing=db.query(Book).filter(Book.isbn==isbn).first()
        if existing is None: existing=db.query(Book).filter(Book.title.ilike(title)).first()
        savepoint = db.begin_nested()
        row_created = row_updated = 0
        try:
            price=Decimal(data.get("price") or "0")
            stock=int(data.get("stock_quantity") or 0)
            year=int(data["publication_year"]) if data.get("publication_year") else None
            pages=int(data["pages"]) if data.get("pages") else None
            if price < 0 or stock < 0: raise ValueError("Цена/остаток не могут быть отрицательными")
            authors=[_find_or_create_author(db,n) for n in _split_names(data.get("authors"))]
            categories=[_find_or_create_category(db,n) for n in _split_names(data.get("categories"))]
            publisher=_find_or_create_publisher(db,data["publisher"]) if data.get("publisher") else None
            if existing:
                if isbn and existing.isbn != isbn:
                    other=db.query(Book).filter(Book.isbn==isbn,Book.id!=existing.id).first()
                    if other: raise ValueError("ISBN уже используется другой книгой")
                old_stock=existing.stock_quantity
                existing.title=title; existing.isbn=isbn; existing.price=float(price); existing.stock_quantity=stock
                existing.description=data.get("description") or existing.description
                existing.publication_year=year if year is not None else existing.publication_year
                existing.pages=pages if pages is not None else existing.pages
                existing.language=data.get("language") or existing.language
                existing.cover_url=data.get("cover_url") or existing.cover_url
                if authors: existing.authors=authors
                if categories: existing.categories=categories
                if publisher: existing.publisher=publisher
                if old_stock != stock: db.add(StockMovement(book_id=existing.id,delta=stock-old_stock,resulting_stock=stock,reason="Импорт CSV",user_id=admin.id))
                row_updated=1
            else:
                book=Book(title=title,isbn=isbn,price=float(price),stock_quantity=stock,description=data.get("description") or None,publication_year=year,pages=pages,language=data.get("language") or "Русский",cover_url=data.get("cover_url") or None,authors=authors,categories=categories,publisher=publisher,is_active=True)
                db.add(book); db.flush()
                if stock: db.add(StockMovement(book_id=book.id,delta=stock,resulting_stock=stock,reason="Импорт CSV",user_id=admin.id))
                row_created=1
            db.flush(); savepoint.commit(); created+=row_created; updated+=row_updated
        except Exception as exc:
            savepoint.rollback(); skipped+=1; errors.append({"line":line_no,"title":title,"error":str(exc)[:200]})
    db.commit()
    return {"created":created,"updated":updated,"skipped":skipped,"errors":errors[:100],"total_rows":created+updated+skipped}


@router.post("/catalog/bulk-price")
def bulk_price(payload: dict, db: Session=Depends(get_db), admin: User=ADMIN):
    ids=payload.get("book_ids") or []
    mode=payload.get("mode")
    value=payload.get("value")
    if not ids: raise HTTPException(400,detail="Выберите книги")
    if mode not in {"set","percent","add"}: raise HTTPException(400,detail="Неизвестный режим")
    try: amount=Decimal(str(value))
    except Exception: raise HTTPException(400,detail="Некорректное значение")
    if mode=="percent" and amount < -100: raise HTTPException(400,detail="Снижение не может превышать 100%")
    if mode=="set" and amount < 0: raise HTTPException(400,detail="Цена не может быть отрицательной")
    books=db.query(Book).filter(Book.id.in_(ids)).all(); count=0
    for book in books:
        old=Decimal(str(book.price or 0))
        new=amount if mode=="set" else old*(Decimal(1)+amount/Decimal(100)) if mode=="percent" else old+amount
        if new < 0: raise HTTPException(400,detail=f"Цена книги «{book.title}» стала отрицательной")
        book.price=float(new.quantize(Decimal("0.01"))); count+=1
    db.commit()
    return {"updated":count}


@router.get("/reports/catalog.xlsx")
def export_catalog_xlsx(db: Session=Depends(get_db), _: User=ADMIN):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError: raise HTTPException(500,detail="Для экспорта Excel установите openpyxl")
    wb=Workbook(); ws=wb.active; ws.title="Каталог"
    headers=["ID","Название","ISBN","Авторы","Категории","Издательство","Цена","Остаток","Год","Страниц","Язык","Активна"]
    ws.append(headers)
    for h in ws[1]: h.font=Font(bold=True,color="FFFFFF"); h.fill=PatternFill("solid",fgColor="17324D")
    for b in db.query(Book).all():
        ws.append([b.id,b.title,b.isbn or "",", ".join(a.full_name for a in b.authors),", ".join(c.name for c in b.categories),b.publisher.name if b.publisher else "",float(b.price or 0),b.stock_quantity,b.publication_year,b.pages,b.language,"Да" if b.is_active else "Нет"])
    ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions
    for col in ws.columns:
        width=min(45,max(12,max(len(str(c.value or "")) for c in col)+2)); ws.column_dimensions[get_column_letter(col[0].column)].width=width
    output=io.BytesIO(); wb.save(output); output.seek(0)
    return StreamingResponse(output,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":"attachment; filename=bookstore_catalog.xlsx"})


@router.post("/restore")
def restore_backup(file: UploadFile=File(...), db: Session=Depends(get_db), _: User=ADMIN):
    if not engine.url.drivername.startswith("sqlite"):
        raise HTTPException(501,detail="Восстановление из файла поддерживается только SQLite")
    if not file.filename or not file.filename.lower().endswith((".sqlite3",".db",".sqlite")):
        raise HTTPException(400,detail="Файл должен быть SQLite (.sqlite3/.db/.sqlite)")
    uploaded=file.file.read(100*1024*1024+1)
    if len(uploaded)>100*1024*1024: raise HTTPException(413,detail="Файл резервной копии превышает 100 МБ")
    temp=Path(tempfile.gettempdir())/f"bookstore_restore_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.sqlite3"
    with temp.open("wb") as out: out.write(uploaded)
    check=sqlite3.connect(f"file:{temp}?mode=ro",uri=True)
    try:
        integrity=check.execute("PRAGMA integrity_check").fetchone()[0]
        tables={x[0] for x in check.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        required={"books","users","orders"}
        columns_ok=all({c[1] for c in check.execute(f"PRAGMA table_info({table})")} >= expected for table,expected in {"books":{"id","title"},"users":{"id"},"orders":{"id"}}.items())
        if integrity!="ok" or not required.issubset(tables) or not columns_ok: raise HTTPException(400,detail="Файл не является корректной резервной копией магазина")
    finally: check.close()
    active=Path(engine.url.database or "")
    if not engine.url.database: raise HTTPException(400,detail="Для восстановления нужен файловый SQLite, а не база в памяти")
    if not active.parent.exists(): active.parent.mkdir(parents=True,exist_ok=True)
    safety=Path(tempfile.gettempdir())/f"bookstore_before_restore_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.sqlite3"
    if active.exists():
        db.close(); engine.dispose(); current=sqlite3.connect(str(active)); safe=sqlite3.connect(str(safety))
        try: current.backup(safe)
        finally: safe.close();current.close();engine.dispose()
    try:
        db.close(); engine.dispose(); source=sqlite3.connect(str(temp)); target=sqlite3.connect(str(active))
        try: source.backup(target)
        finally: target.close();source.close();engine.dispose()
    except Exception:
        if safety.exists():
            recovery=sqlite3.connect(str(safety)); target=sqlite3.connect(str(active))
            try: recovery.backup(target)
            finally: target.close();recovery.close();engine.dispose()
        raise HTTPException(500,detail="Не удалось восстановить базу; исходная база восстановлена из временной копии")
    temp.unlink(missing_ok=True);safety.unlink(missing_ok=True)
    return {"restored":True,"message":"Резервная копия восстановлена. Перезагрузите приложение."}


@router.get("/reports/sales.xlsx")
def export_sales_xlsx(from_date:datetime|None=None,to_date:datetime|None=None,db:Session=Depends(get_db),_:User=ADMIN):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError: raise HTTPException(500,detail="Для экспорта Excel установите openpyxl")
    q=db.query(Order).filter(Order.status.in_(["completed","shipped"]))
    if from_date:q=q.filter(Order.created_at>=from_date)
    if to_date:q=q.filter(Order.created_at<=to_date)
    orders=q.order_by(Order.created_at.asc()).all()
    wb=Workbook(); summary=wb.active; summary.title="Сводка"
    summary.append(["Показатель","Значение"]); summary.append(["Заказов",len(orders)]); summary.append(["Выручка",sum(float(o.total or 0) for o in orders)]); summary.append(["Средний чек",sum(float(o.total or 0) for o in orders)/len(orders) if orders else 0])
    daily=wb.create_sheet("По дням"); daily.append(["Дата","Заказов","Выручка"])
    grouped={}
    for o in orders:
        key=o.created_at.strftime("%Y-%m-%d"); grouped.setdefault(key,[0,0.0]); grouped[key][0]+=1; grouped[key][1]+=float(o.total or 0)
    for key,(count,revenue) in sorted(grouped.items()):daily.append([key,count,revenue])
    top=wb.create_sheet("Книги"); top.append(["Книга","Количество","Выручка"])
    iq=db.query(OrderItem.title_snapshot,func.sum(OrderItem.quantity),func.sum(OrderItem.line_total)).join(Order).filter(Order.status.in_(["completed","shipped"]))
    if from_date:iq=iq.filter(Order.created_at>=from_date)
    if to_date:iq=iq.filter(Order.created_at<=to_date)
    for row in iq.group_by(OrderItem.title_snapshot).order_by(func.sum(OrderItem.quantity).desc()).all():top.append([row[0],int(row[1] or 0),float(row[2] or 0)])
    for ws in wb.worksheets:
        ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions
        for c in ws[1]:c.font=Font(bold=True,color="FFFFFF");c.fill=PatternFill("solid",fgColor="17324D")
        for col in ws.columns:ws.column_dimensions[get_column_letter(col[0].column)].width=min(40,max(12,max(len(str(c.value or "")) for c in col)+2))
    output=io.BytesIO();wb.save(output);output.seek(0)
    return StreamingResponse(output,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":"attachment; filename=bookstore_sales.xlsx"})
