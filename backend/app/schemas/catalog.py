from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator
from typing import Optional

class AuthorBase(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    biography: Optional[str] = None
class AuthorCreate(AuthorBase): pass
class AuthorUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    biography: Optional[str] = None
class AuthorRead(AuthorBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class CategoryBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=140)
    description: Optional[str] = None
class CategoryCreate(CategoryBase): pass
class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    slug: Optional[str] = Field(default=None, min_length=1, max_length=140)
    description: Optional[str] = None
class CategoryRead(CategoryBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class PublisherBase(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    city: Optional[str] = None
    website: Optional[str] = None
class PublisherCreate(PublisherBase): pass
class PublisherUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=180)
    city: Optional[str] = None
    website: Optional[str] = None
class PublisherRead(PublisherBase):
    id: int
    model_config = ConfigDict(from_attributes=True)

class BookBase(BaseModel):
    isbn: Optional[str] = Field(default=None, max_length=20)
    title: str = Field(min_length=1, max_length=300)
    subtitle: Optional[str] = None
    description: Optional[str] = None
    publication_year: Optional[int] = Field(default=None, ge=0, le=2100)
    pages: Optional[int] = Field(default=None, ge=1)
    language: str = "Русский"
    cover_url: Optional[str] = Field(default=None, max_length=500)
    price: float = Field(ge=0)
    stock_quantity: int = Field(ge=0, default=0)
    is_active: bool = True
    publisher_id: Optional[int] = None
    author_ids: list[int] = Field(default_factory=list)
    category_ids: list[int] = Field(default_factory=list)
    @field_validator("isbn")
    @classmethod
    def normalize_isbn(cls, v):
        if v is None or not v.strip(): return None
        digits = ''.join(ch for ch in v if ch.isdigit() or ch.upper() == 'X')
        if len(digits) not in (10, 13): raise ValueError("ISBN must contain 10 or 13 characters")
        if len(digits) == 10:
            total = sum((10-i) * (int(ch) if ch.isdigit() else 10) for i,ch in enumerate(digits))
            if total % 11: raise ValueError("Invalid ISBN-10 checksum")
        else:
            if not digits.isdigit(): raise ValueError("ISBN-13 must contain digits only")
            total = sum(int(ch) * (1 if i%2==0 else 3) for i,ch in enumerate(digits[:12]))
            if (10-total%10)%10 != int(digits[-1]): raise ValueError("Invalid ISBN-13 checksum")
        return digits
class BookCreate(BookBase): pass
class BookUpdate(BaseModel):
    @field_validator("isbn")
    @classmethod
    def normalize_isbn(cls, v):
        if v is None or not v.strip(): return None
        digits = ''.join(ch for ch in v if ch.isdigit() or ch.upper() == 'X')
        if len(digits) not in (10, 13): raise ValueError("ISBN must contain 10 or 13 characters")
        if len(digits) == 10:
            if digits[-1].upper() == 'X' and not digits[:-1].isdigit(): raise ValueError("Invalid ISBN-10")
            total = sum((10-i) * (int(ch) if ch.isdigit() else 10) for i,ch in enumerate(digits))
            if total % 11: raise ValueError("Invalid ISBN-10 checksum")
        else:
            if not digits.isdigit(): raise ValueError("ISBN-13 must contain digits only")
            total = sum(int(ch) * (1 if i%2==0 else 3) for i,ch in enumerate(digits[:12]))
            if (10-total%10)%10 != int(digits[-1]): raise ValueError("Invalid ISBN-13 checksum")
        return digits
    isbn: Optional[str] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=300)
    subtitle: Optional[str] = None
    description: Optional[str] = None
    publication_year: Optional[int] = Field(default=None, ge=0, le=2100)
    pages: Optional[int] = Field(default=None, ge=1)
    language: Optional[str] = None
    cover_url: Optional[str] = Field(default=None, max_length=500)
    price: Optional[float] = Field(default=None, ge=0)
    stock_quantity: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None
    publisher_id: Optional[int] = None
    author_ids: Optional[list[int]] = None
    category_ids: Optional[list[int]] = None
class StockAdjustment(BaseModel):
    delta: int
    reason: str = Field(min_length=2, max_length=300)
    @field_validator("delta")
    @classmethod
    def nonzero_delta(cls, v):
        if v == 0: raise ValueError("delta must not be zero")
        return v
class BookRead(BaseModel):
    id: int
    isbn: Optional[str]
    title: str
    subtitle: Optional[str]
    description: Optional[str]
    publication_year: Optional[int]
    pages: Optional[int]
    language: str
    cover_url: Optional[str]
    price: float
    stock_quantity: int
    is_active: bool
    publisher_id: Optional[int]
    authors: list[AuthorRead]
    categories: list[CategoryRead]
    model_config = ConfigDict(from_attributes=True)
class PaginatedBooks(BaseModel):
    items: list[BookRead]
    total: int
    page: int
    page_size: int
    pages: int
