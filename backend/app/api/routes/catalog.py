from pathlib import Path
from uuid import uuid4
from math import ceil
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import or_, asc, desc
from app.db.session import get_db
from app.models import Book, Author, Category, Publisher
from app.models.catalog import StockMovement
from app.models.users import User
from app.schemas.catalog import (BookRead, BookCreate, BookUpdate, PaginatedBooks, StockAdjustment,
 AuthorRead, AuthorCreate, AuthorUpdate, CategoryRead, CategoryCreate, CategoryUpdate,
 PublisherRead, PublisherCreate, PublisherUpdate)
from app.api.deps import require_roles

router = APIRouter(prefix="/catalog", tags=["catalog"])
MANAGERS = Depends(require_roles("admin", "manager"))
BOOK_LOAD = (selectinload(Book.authors), selectinload(Book.categories), selectinload(Book.publisher))
UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads" / "covers"
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}

def book_query(db): return db.query(Book).options(*BOOK_LOAD)
def resolve_relations(db, author_ids, category_ids, publisher_id):
    authors = db.query(Author).filter(Author.id.in_(author_ids)).all() if author_ids else []
    categories = db.query(Category).filter(Category.id.in_(category_ids)).all() if category_ids else []
    if len(authors) != len(set(author_ids)): raise HTTPException(400, "Unknown author id")
    if len(categories) != len(set(category_ids)): raise HTTPException(400, "Unknown category id")
    publisher = db.query(Publisher).filter(Publisher.id == publisher_id).first() if publisher_id else None
    if publisher_id and not publisher: raise HTTPException(400, "Unknown publisher id")
    return authors, categories, publisher

def get_book_or_404(db, book_id):
    book = book_query(db).filter(Book.id == book_id).first()
    if not book: raise HTTPException(404, "Book not found")
    return book

def conflict_commit(db, message="Conflict: duplicate or invalid catalog value"):
    try: db.commit()
    except Exception:
        db.rollback(); raise HTTPException(409, message)

# Public catalog endpoints. The original list endpoint remains compatible.
@router.get("/books", response_model=list[BookRead])
def list_books(q: str | None = Query(None, description="Search title, ISBN or author"), category_id: int | None = None,
              author_id: int | None = None, active_only: bool = True, min_price: float | None = Query(None, ge=0),
              max_price: float | None = Query(None, ge=0), in_stock: bool | None = None,
              year_from: int | None = Query(None, ge=0), year_to: int | None = Query(None, ge=0),
              sort: str = Query("title", pattern="^(title|price|year|stock|created)$"),
              order: str = Query("asc", pattern="^(asc|desc)$"), limit: int = Query(20, ge=1, le=100),
              offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    query = book_query(db)
    if active_only: query = query.filter(Book.is_active.is_(True))
    if q:
        term = f"%{q.strip()}%"
        query = query.outerjoin(Book.authors).filter(or_(Book.title.ilike(term), Book.isbn.ilike(term), Author.full_name.ilike(term)))
    if category_id: query = query.join(Book.categories).filter(Category.id == category_id)
    if author_id: query = query.join(Book.authors).filter(Author.id == author_id)
    if min_price is not None: query = query.filter(Book.price >= min_price)
    if max_price is not None: query = query.filter(Book.price <= max_price)
    if in_stock is True: query = query.filter(Book.stock_quantity > 0)
    elif in_stock is False: query = query.filter(Book.stock_quantity <= 0)
    if year_from is not None: query = query.filter(Book.publication_year >= year_from)
    if year_to is not None: query = query.filter(Book.publication_year <= year_to)
    sort_map = {"title": Book.title, "price": Book.price, "year": Book.publication_year, "stock": Book.stock_quantity, "created": Book.created_at}
    sort_col = sort_map[sort]
    query = query.order_by((desc(sort_col) if order == "desc" else asc(sort_col)), Book.id.asc())
    return query.offset(offset).limit(limit).all()

@router.get("/books/search", response_model=PaginatedBooks)
def paginated_books(q: str | None = None, category_id: int | None = None, author_id: int | None = None,
                   min_price: float | None = Query(None, ge=0), max_price: float | None = Query(None, ge=0),
                   in_stock: bool | None = None, year_from: int | None = Query(None, ge=0), year_to: int | None = Query(None, ge=0),
                   active_only: bool = True, sort: str = Query("title", pattern="^(title|price|year|stock|created)$"),
                   order: str = Query("asc", pattern="^(asc|desc)$"), page: int = Query(1, ge=1),
                   page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    # Build same filter set and count without pagination.
    query = book_query(db)
    if active_only: query = query.filter(Book.is_active.is_(True))
    if q:
        term=f"%{q.strip()}%"; query=query.outerjoin(Book.authors).filter(or_(Book.title.ilike(term), Book.isbn.ilike(term), Author.full_name.ilike(term)))
    if category_id: query=query.join(Book.categories).filter(Category.id==category_id)
    if author_id: query=query.join(Book.authors).filter(Author.id==author_id)
    if min_price is not None: query=query.filter(Book.price>=min_price)
    if max_price is not None: query=query.filter(Book.price<=max_price)
    if in_stock is True: query=query.filter(Book.stock_quantity>0)
    elif in_stock is False: query=query.filter(Book.stock_quantity<=0)
    if year_from is not None: query=query.filter(Book.publication_year>=year_from)
    if year_to is not None: query=query.filter(Book.publication_year<=year_to)
    total=query.distinct(Book.id).count()
    sort_map={"title":Book.title,"price":Book.price,"year":Book.publication_year,"stock":Book.stock_quantity,"created":Book.created_at}
    query=query.order_by(desc(sort_map[sort]) if order=="desc" else asc(sort_map[sort]), Book.id.asc())
    items=query.offset((page-1)*page_size).limit(page_size).all()
    return {"items":items,"total":total,"page":page,"page_size":page_size,"pages":ceil(total/page_size) if total else 0}

@router.get("/books/{book_id}", response_model=BookRead)
def get_book(book_id: int, db: Session = Depends(get_db)): return get_book_or_404(db, book_id)

@router.post("/books", response_model=BookRead, status_code=201)
def create_book(payload: BookCreate, db: Session = Depends(get_db), user: User = MANAGERS):
    data=payload.model_dump(); author_ids=data.pop("author_ids"); category_ids=data.pop("category_ids"); publisher_id=data.get("publisher_id")
    authors,categories,publisher=resolve_relations(db,author_ids,category_ids,publisher_id)
    book=Book(**data,authors=authors,categories=categories,publisher=publisher)
    db.add(book); conflict_commit(db,"ISBN already exists or data conflict"); db.refresh(book)
    if book.stock_quantity:
        db.add(StockMovement(book_id=book.id,delta=book.stock_quantity,resulting_stock=book.stock_quantity,reason="Initial stock",user_id=user.id)); db.commit()
    return get_book_or_404(db,book.id)

@router.patch("/books/{book_id}", response_model=BookRead)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db), _: User = MANAGERS):
    book=get_book_or_404(db,book_id); data=payload.model_dump(exclude_unset=True)
    author_ids=data.pop("author_ids",None); category_ids=data.pop("category_ids",None); publisher_id=data.get("publisher_id",book.publisher_id)
    if author_ids is not None:
        authors=db.query(Author).filter(Author.id.in_(author_ids)).all() if author_ids else []
        if len(authors)!=len(set(author_ids)): raise HTTPException(400,"Unknown author id")
        book.authors=authors
    if category_ids is not None:
        categories=db.query(Category).filter(Category.id.in_(category_ids)).all() if category_ids else []
        if len(categories)!=len(set(category_ids)): raise HTTPException(400,"Unknown category id")
        book.categories=categories
    if "publisher_id" in data:
        publisher=db.query(Publisher).filter(Publisher.id==publisher_id).first() if publisher_id else None
        if publisher_id and not publisher: raise HTTPException(400,"Unknown publisher id")
        book.publisher=publisher
    old_stock=book.stock_quantity
    for key,value in data.items(): setattr(book,key,value)
    if "stock_quantity" in data and data["stock_quantity"] != old_stock:
        delta=data["stock_quantity"]-old_stock
        db.add(StockMovement(book_id=book.id,delta=delta,resulting_stock=book.stock_quantity,reason="Stock set through book edit",user_id=_.id))
    conflict_commit(db,"ISBN already exists or data conflict")
    return get_book_or_404(db,book_id)

@router.delete("/books/{book_id}")
def soft_delete_book(book_id: int, db: Session = Depends(get_db), _: User = MANAGERS):
    book=get_book_or_404(db,book_id); book.is_active=False; db.commit()
    return {"id":book.id,"is_active":False,"message":"Book hidden from public catalog; record retained"}

@router.post("/books/{book_id}/stock")
def adjust_stock(book_id: int, payload: StockAdjustment, db: Session = Depends(get_db), user: User = MANAGERS):
    book=get_book_or_404(db,book_id)
    new_stock=book.stock_quantity+payload.delta
    if new_stock<0: raise HTTPException(400,"Stock cannot become negative")
    book.stock_quantity=new_stock
    db.add(StockMovement(book_id=book.id,delta=payload.delta,resulting_stock=new_stock,reason=payload.reason,user_id=user.id))
    db.commit(); return {"book_id":book.id,"delta":payload.delta,"stock_quantity":new_stock}

@router.get("/books/{book_id}/stock-history")
def stock_history(book_id: int, db: Session = Depends(get_db), _: User = MANAGERS):
    get_book_or_404(db,book_id)
    return db.query(StockMovement).filter(StockMovement.book_id==book_id).order_by(StockMovement.created_at.desc()).all()

@router.post("/books/{book_id}/cover", response_model=BookRead)
def upload_cover(book_id: int, file: UploadFile = File(...), db: Session = Depends(get_db), _: User = MANAGERS):
    book=get_book_or_404(db,book_id)
    ext=Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXT: raise HTTPException(400,"Cover must be JPG, PNG or WEBP")
    if file.content_type not in {"image/jpeg","image/png","image/webp"}: raise HTTPException(400,"Unsupported image content type")
    contents=file.file.read(5*1024*1024+1)
    if len(contents)>5*1024*1024: raise HTTPException(413,"Image exceeds 5 MB")
    UPLOAD_DIR.mkdir(parents=True,exist_ok=True)
    filename=f"{uuid4().hex}{ext}"; (UPLOAD_DIR/filename).write_bytes(contents)
    book.cover_url=f"/uploads/covers/{filename}"; db.commit()
    return get_book_or_404(db,book_id)

# Reference-data CRUD
@router.get("/authors", response_model=list[AuthorRead])
def list_authors(q: str | None = None, limit: int = Query(100,ge=1,le=200), db: Session = Depends(get_db)):
    query=db.query(Author)
    if q: query=query.filter(Author.full_name.ilike(f"%{q.strip()}%"))
    return query.order_by(Author.full_name).limit(limit).all()
@router.post("/authors", response_model=AuthorRead, status_code=201)
def create_author(payload: AuthorCreate, db: Session = Depends(get_db), _: User = MANAGERS):
    item=Author(**payload.model_dump()); db.add(item); db.commit(); db.refresh(item); return item
@router.patch("/authors/{item_id}", response_model=AuthorRead)
def update_author(item_id:int,payload:AuthorUpdate,db:Session=Depends(get_db),_:User=MANAGERS):
    item=db.get(Author,item_id)
    if not item: raise HTTPException(404,"Author not found")
    for k,v in payload.model_dump(exclude_unset=True).items(): setattr(item,k,v)
    db.commit(); db.refresh(item); return item
@router.delete("/authors/{item_id}")
def delete_author(item_id:int,db:Session=Depends(get_db),_:User=MANAGERS):
    item=db.get(Author,item_id)
    if not item: raise HTTPException(404,"Author not found")
    if item.books: raise HTTPException(409,"Author is linked to books")
    db.delete(item); db.commit(); return {"deleted":True}

@router.get("/categories", response_model=list[CategoryRead])
def list_categories(db:Session=Depends(get_db)): return db.query(Category).order_by(Category.name).all()
@router.post("/categories",response_model=CategoryRead,status_code=201)
def create_category(payload:CategoryCreate,db:Session=Depends(get_db),_:User=MANAGERS):
    item=Category(**payload.model_dump()); db.add(item); conflict_commit(db,"Category name or slug already exists"); db.refresh(item); return item
@router.patch("/categories/{item_id}",response_model=CategoryRead)
def update_category(item_id:int,payload:CategoryUpdate,db:Session=Depends(get_db),_:User=MANAGERS):
    item=db.get(Category,item_id)
    if not item: raise HTTPException(404,"Category not found")
    for k,v in payload.model_dump(exclude_unset=True).items(): setattr(item,k,v)
    conflict_commit(db,"Category name or slug already exists"); db.refresh(item); return item
@router.delete("/categories/{item_id}")
def delete_category(item_id:int,db:Session=Depends(get_db),_:User=MANAGERS):
    item=db.get(Category,item_id)
    if not item: raise HTTPException(404,"Category not found")
    if item.books: raise HTTPException(409,"Category is linked to books")
    db.delete(item); db.commit(); return {"deleted":True}

@router.get("/publishers",response_model=list[PublisherRead])
def list_publishers(db:Session=Depends(get_db)): return db.query(Publisher).order_by(Publisher.name).all()
@router.post("/publishers",response_model=PublisherRead,status_code=201)
def create_publisher(payload:PublisherCreate,db:Session=Depends(get_db),_:User=MANAGERS):
    item=Publisher(**payload.model_dump()); db.add(item); conflict_commit(db,"Publisher already exists"); db.refresh(item); return item
@router.patch("/publishers/{item_id}",response_model=PublisherRead)
def update_publisher(item_id:int,payload:PublisherUpdate,db:Session=Depends(get_db),_:User=MANAGERS):
    item=db.get(Publisher,item_id)
    if not item: raise HTTPException(404,"Publisher not found")
    for k,v in payload.model_dump(exclude_unset=True).items(): setattr(item,k,v)
    conflict_commit(db,"Publisher already exists"); db.refresh(item); return item
@router.delete("/publishers/{item_id}")
def delete_publisher(item_id:int,db:Session=Depends(get_db),_:User=MANAGERS):
    item=db.get(Publisher,item_id)
    if not item: raise HTTPException(404,"Publisher not found")
    if item.books: raise HTTPException(409,"Publisher is linked to books")
    db.delete(item); db.commit(); return {"deleted":True}
