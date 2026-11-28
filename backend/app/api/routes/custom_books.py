import json
from datetime import datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import CustomBookRequest, FeedbackMessage, CustomBookMessage, User
from app.api.deps import get_optional_user, get_current_user, require_roles

router=APIRouter(tags=["custom-books", "feedback"])
MANAGERS=Depends(require_roles("admin","manager"))

class CustomBookCreate(BaseModel):
    customer_name: str=Field(min_length=1,max_length=160)
    customer_email: str=Field(min_length=3,max_length=255)
    title: str=Field(min_length=1,max_length=300)
    genre: str=Field(min_length=1,max_length=120)
    style: str=Field(min_length=1,max_length=120)
    inspiration_book: str|None=None
    pages: int
    prompt: str=Field(default="",max_length=5000)
    synopsis: str=Field(default="",max_length=8000)
    world_description: str=Field(default="",max_length=8000)
    audience: str=Field(default="Для широкого круга читателей",max_length=160)
    tone: str=Field(default="",max_length=160)
    themes: str=Field(default="",max_length=2000)
    narrator: str=Field(default="",max_length=160)
    ending_preference: str=Field(default="",max_length=160)
    dedication: str=Field(default="",max_length=2000)
    characters: list[dict]=Field(default_factory=list)
    chapters: list[dict]=Field(default_factory=list)
    illustrations: list[dict]=Field(default_factory=list)
    sample_e_book: bool=False
    full_e_book: bool=False
    printed_book: bool=False
    @field_validator("characters", "chapters")
    @classmethod
    def structured_lists_valid(cls,v):
        if len(v)>50: raise ValueError("Максимум 50 элементов в списке")
        if any(not isinstance(x,dict) for x in v): raise ValueError("Элементы должны быть объектами")
        return v
    @field_validator("illustrations")
    @classmethod
    def illustrations_valid(cls,v):
        if len(v)>8: raise ValueError("Можно приложить максимум 8 изображений")
        total=0
        for item in v:
            if not isinstance(item,dict): raise ValueError("Некорректное вложение")
            data=str(item.get("data_url", ""))
            if data and not data.startswith("data:image/"): raise ValueError("Допускаются только изображения")
            total += len(data)
        if total>32*1024*1024: raise ValueError("Общий размер изображений превышает лимит")
        return v
    @field_validator("pages")
    @classmethod
    def pages_valid(cls,v):
        if v<20 or v%4: raise ValueError("Количество страниц должно быть не менее 20 и кратно 4")
        if v>400: raise ValueError("Максимум 400 страниц в демо-конфигураторе")
        return v

class FeedbackCreate(BaseModel):
    name: str=Field(min_length=1,max_length=160)
    email: str=Field(min_length=3,max_length=255)
    subject: str=Field(default="Обратная связь",max_length=200)
    message: str=Field(min_length=5,max_length=5000)

def calc_price(p):
    # Demo pricing is transparent and configurable later in admin settings.
    amount=Decimal("900") + Decimal(p.pages)*Decimal("8")
    if p.sample_e_book: amount += Decimal("250")
    if p.full_e_book: amount += Decimal("450")
    if p.printed_book: amount += Decimal("25")*Decimal(p.pages)+Decimal("700")
    amount += Decimal(len(p.illustrations))*Decimal("120")
    return amount.quantize(Decimal("0.01"))

@router.post("/custom-books",status_code=201)
def create_custom_book(payload:CustomBookCreate,db:Session=Depends(get_db),user:User|None=Depends(get_optional_user)):
    if not (payload.sample_e_book or payload.full_e_book or payload.printed_book): raise HTTPException(400,"Выберите хотя бы один вариант получения книги")
    price=calc_price(payload)
    row=CustomBookRequest(user_id=user.id if user else None,customer_name=payload.customer_name.strip(),customer_email=payload.customer_email.strip().lower(),title=payload.title.strip(),genre=payload.genre,style=payload.style,inspiration_book=payload.inspiration_book,pages=payload.pages,prompt=payload.prompt,synopsis=payload.synopsis,world_description=payload.world_description,audience=payload.audience,tone=payload.tone,themes=payload.themes,narrator=payload.narrator,ending_preference=payload.ending_preference,dedication=payload.dedication,characters_json=json.dumps(payload.characters,ensure_ascii=False),chapters_json=json.dumps(payload.chapters,ensure_ascii=False),illustrations_json=json.dumps(payload.illustrations,ensure_ascii=False),sample_e_book=payload.sample_e_book,full_e_book=payload.full_e_book,printed_book=payload.printed_book,price=price,status="new",payment_status="unpaid",payment_method="demo_online")
    db.add(row);db.commit();db.refresh(row)
    return {"id":row.id,"status":row.status,"price":float(row.price),"message":"Заявка принята. Оплата будет подключена в следующем этапе."}


def serialize_custom_book(r):
    return {"id":r.id,"customer_name":r.customer_name,"customer_email":r.customer_email,"title":r.title,"genre":r.genre,"style":r.style,"inspiration_book":r.inspiration_book,"pages":r.pages,"prompt":r.prompt,"synopsis":r.synopsis,"world_description":r.world_description,"audience":r.audience,"tone":r.tone,"themes":r.themes,"narrator":r.narrator,"ending_preference":r.ending_preference,"dedication":r.dedication,"characters":json.loads(r.characters_json or "[]"),"chapters":json.loads(r.chapters_json or "[]"),"admin_notes":r.admin_notes,"customer_message":r.customer_message,"illustrations":json.loads(r.illustrations_json or "[]"),"sample_e_book":r.sample_e_book,"full_e_book":r.full_e_book,"printed_book":r.printed_book,"price":float(r.price),"status":r.status,"payment_status":r.payment_status,"payment_method":r.payment_method,"created_at":r.created_at,"updated_at":r.updated_at}

@router.get("/custom-books/mine")
def my_custom_books(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    rows=db.query(CustomBookRequest).filter(CustomBookRequest.user_id==user.id).order_by(CustomBookRequest.created_at.desc()).all()
    items=[serialize_custom_book(r) for r in rows]
    from app.models import CustomBookChapter
    for row,item in zip(rows,items):
        item["approved_chapters_count"]=db.query(CustomBookChapter).filter_by(request_id=row.id,status="approved").count()
        item.pop("admin_notes",None)
    return {"items":items,"total":len(rows)}

@router.get("/custom-books/{request_id}")
def get_my_custom_book(request_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    row=db.query(CustomBookRequest).filter(CustomBookRequest.id==request_id).first()
    if not row: raise HTTPException(404,"Проект книги не найден")
    if row.user_id!=user.id: raise HTTPException(403,"Нет доступа к этому проекту")
    result=serialize_custom_book(row)
    from app.models import CustomBookChapter
    result["approved_chapters_count"]=db.query(CustomBookChapter).filter_by(request_id=row.id,status="approved").count()
    # Internal moderation notes are not exposed to customers.
    result.pop("admin_notes",None)
    return result


@router.get("/custom-books/{request_id}/chapters")
def my_custom_book_chapters(request_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    from app.models import CustomBookChapter
    row=db.query(CustomBookRequest).filter_by(id=request_id).first()
    if not row: raise HTTPException(404,"Проект книги не найден")
    if row.user_id!=user.id: raise HTTPException(403,"Нет доступа к этому проекту")
    chapters=db.query(CustomBookChapter).filter_by(request_id=request_id,status="approved").order_by(CustomBookChapter.chapter_number).all()
    return [{"id":c.id,"chapter_number":c.chapter_number,"title":c.title,"outline":c.outline,"text":c.edited_text or c.generated_text,"image_data_url":c.image_data_url,"image_prompt":c.image_prompt,"status":c.status,"updated_at":c.updated_at} for c in chapters]

class CustomBookMessageCreate(BaseModel):
    message: str=Field(min_length=2,max_length=5000)

def serialize_book_message(m):
    return {"id":m.id,"request_id":m.request_id,"author_type":m.author_type,"message":m.message,"created_at":m.created_at}

@router.get("/custom-books/messages/mine")
def my_custom_book_messages(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    ids=[r.id for r in db.query(CustomBookRequest.id).filter(CustomBookRequest.user_id==user.id).all()]
    if not ids:return {"items":[]}
    rows=db.query(CustomBookMessage).filter(CustomBookMessage.request_id.in_(ids)).order_by(CustomBookMessage.created_at.asc()).all()
    return {"items":[serialize_book_message(m) for m in rows]}

@router.post("/custom-books/{request_id}/messages",status_code=201)
def create_custom_book_message(request_id:int,payload:CustomBookMessageCreate,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    row=db.query(CustomBookRequest).filter_by(id=request_id).first()
    if not row:raise HTTPException(404,"Проект книги не найден")
    if row.user_id!=user.id:raise HTTPException(403,"Нет доступа к этому проекту")
    message=CustomBookMessage(request_id=request_id,author_type="customer",message=payload.message.strip())
    db.add(message);db.commit();db.refresh(message)
    return serialize_book_message(message)

@router.get("/admin/custom-books/{request_id}/messages")
def admin_custom_book_messages(request_id:int,db:Session=Depends(get_db),_:User=MANAGERS):
    if not db.query(CustomBookRequest).filter_by(id=request_id).first():raise HTTPException(404,"Проект книги не найден")
    rows=db.query(CustomBookMessage).filter_by(request_id=request_id).order_by(CustomBookMessage.created_at.asc()).all()
    return [serialize_book_message(m) for m in rows]

@router.post("/admin/custom-books/{request_id}/messages",status_code=201)
def admin_reply_custom_book_message(request_id:int,payload:CustomBookMessageCreate,db:Session=Depends(get_db),_:User=MANAGERS):
    if not db.query(CustomBookRequest).filter_by(id=request_id).first():raise HTTPException(404,"Проект книги не найден")
    message=CustomBookMessage(request_id=request_id,author_type="admin",message=payload.message.strip())
    db.add(message);db.commit();db.refresh(message)
    return serialize_book_message(message)

@router.get("/admin/custom-books")
def admin_custom_books(status:str|None=None,db:Session=Depends(get_db),_:User=MANAGERS):
    q=db.query(CustomBookRequest)
    if status:q=q.filter(CustomBookRequest.status==status)
    rows=q.order_by(CustomBookRequest.created_at.desc()).all()
    return [serialize_custom_book(r) for r in rows]

@router.patch("/admin/custom-books/{request_id}")
def update_custom_book(request_id:int,payload:dict,db:Session=Depends(get_db),_:User=MANAGERS):
    row=db.query(CustomBookRequest).filter_by(id=request_id).first()
    if not row:raise HTTPException(404,"Заявка не найдена")
    editable_fields={"title","genre","style","inspiration_book","pages","prompt","synopsis","world_description","audience","tone","themes","narrator","ending_preference","dedication","admin_notes","customer_message","price"}
    for key in editable_fields:
        if key in payload:
            if key=="price":
                try: row.price=Decimal(str(payload[key]))
                except Exception: raise HTTPException(400,"Некорректная стоимость")
            else: setattr(row,key,payload[key])
    if "characters" in payload: row.characters_json=json.dumps(payload["characters"],ensure_ascii=False)
    if "chapters" in payload: row.chapters_json=json.dumps(payload["chapters"],ensure_ascii=False)
    if "status" in payload:
        if payload["status"] not in {"new","review","approved","in_progress","completed","cancelled"}:raise HTTPException(400,"Некорректный статус")
        row.status=payload["status"]
    if "payment_status" in payload:
        if payload["payment_status"] not in {"unpaid","pending","paid","refunded"}:raise HTTPException(400,"Некорректный статус оплаты")
        row.payment_status=payload["payment_status"]
    db.commit();return {"id":row.id,"status":row.status,"payment_status":row.payment_status}

@router.post("/feedback",status_code=201)
def create_feedback(payload:FeedbackCreate,db:Session=Depends(get_db)):
    row=FeedbackMessage(name=payload.name.strip(),email=payload.email.strip().lower(),subject=payload.subject.strip(),message=payload.message.strip())
    db.add(row);db.commit();db.refresh(row);return {"id":row.id,"message":"Сообщение отправлено"}

@router.get("/admin/feedback")
def admin_feedback(db:Session=Depends(get_db),_:User=MANAGERS):
    rows=db.query(FeedbackMessage).order_by(FeedbackMessage.created_at.desc()).all()
    return [{"id":r.id,"name":r.name,"email":r.email,"subject":r.subject,"message":r.message,"status":r.status,"created_at":r.created_at} for r in rows]

@router.post("/custom-books/{request_id}/demo-payment")
def demo_pay_custom_book(request_id:int,db:Session=Depends(get_db)):
    from app.core.config import settings
    if not settings.demo_mode: raise HTTPException(404,"Demo payments are disabled")
    row=db.query(CustomBookRequest).filter_by(id=request_id).first()
    if not row: raise HTTPException(404,"Заявка не найдена")
    if row.payment_status=="paid": return {"status":"paid","message":"Демо-оплата уже отмечена"}
    row.payment_status="paid"; row.payment_method="demo_online"; db.commit()
    return {"status":"paid","message":"Демо-оплата подтверждена. Реальное списание средств не выполнялось."}
