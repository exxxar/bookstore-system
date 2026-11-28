import json, base64
from datetime import datetime
from typing import Any
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import CustomBookRequest, CustomBookChapter, User
from app.api.deps import require_roles
from app.core.config import settings

router=APIRouter(tags=["book-studio"])
ADMIN=Depends(require_roles("admin","manager"))

class ChapterCreate(BaseModel):
    chapter_number:int=Field(ge=1,le=500)
    title:str=Field(default="",max_length=300)
    outline:str=Field(default="",max_length=10000)
    selected_context:dict[str,Any]=Field(default_factory=dict)

class TextGeneration(BaseModel):
    prompt:str=Field(default="",max_length=15000)
    selected_context:dict[str,Any]=Field(default_factory=dict)
    temperature:float=Field(default=0.8,ge=0,le=2)
    max_tokens:int=Field(default=5000,ge=200,le=16000)

class ImageGeneration(BaseModel):
    prompt:str=Field(min_length=3,max_length=10000)
    size:str=Field(default="1024x1024",pattern="^(512x512|768x768|1024x1024|1024x1536|1536x1024)$")

class ChapterUpdate(BaseModel):
    title:str|None=None
    outline:str|None=None
    selected_context:dict[str,Any]|None=None
    text_prompt:str|None=None
    generated_text:str|None=None
    edited_text:str|None=None
    image_prompt:str|None=None
    image_data_url:str|None=None
    status:str|None=None
    moderation_notes:str|None=None

VALID_STATUSES={"draft","text_generated","image_generated","review","approved","rejected"}
def chapter_dict(c):
    return {"id":c.id,"request_id":c.request_id,"chapter_number":c.chapter_number,"title":c.title,"outline":c.outline,"selected_context":json.loads(c.selected_context_json or "{}"),"text_prompt":c.text_prompt,"generated_text":c.generated_text,"edited_text":c.edited_text,"text_model":c.text_model,"image_prompt":c.image_prompt,"image_data_url":c.image_data_url,"image_model":c.image_model,"status":c.status,"moderation_notes":c.moderation_notes,"created_at":c.created_at,"updated_at":c.updated_at}
def get_request_or_404(db,id):
    row=db.query(CustomBookRequest).filter_by(id=id).first()
    if not row: raise HTTPException(404,"Проект книги не найден")
    return row
def ai_ready():
    if not settings.book_ai_enabled: raise HTTPException(503,"ИИ-генерация отключена в конфигурации")
    if not settings.literouter_api_key: raise HTTPException(503,"Не настроен LITEROUTER_API_KEY в backend/.env (для текста)")

@router.get("/admin/book-studio/config")
def studio_config(_:User=ADMIN):
    return {"enabled":settings.book_ai_enabled,"key_configured":bool(settings.literouter_api_key),"text_base_url":settings.literouter_text_base_url,"text_model":settings.literouter_text_model,"image_key_configured":bool(settings.openrouter_api_key),"image_base_url":settings.openrouter_image_base_url,"image_model":settings.openrouter_image_model,"timeout_seconds":settings.book_ai_timeout_seconds,"setup_url":"https://literouter.com"}

@router.get("/admin/custom-books/{request_id}/chapters")
def list_chapters(request_id:int,db:Session=Depends(get_db),_:User=ADMIN):
    get_request_or_404(db,request_id)
    return [chapter_dict(c) for c in db.query(CustomBookChapter).filter_by(request_id=request_id).order_by(CustomBookChapter.chapter_number,CustomBookChapter.id).all()]

@router.post("/admin/custom-books/{request_id}/chapters",status_code=201)
def create_chapter(request_id:int,payload:ChapterCreate,db:Session=Depends(get_db),_:User=ADMIN):
    get_request_or_404(db,request_id)
    c=CustomBookChapter(request_id=request_id,chapter_number=payload.chapter_number,title=payload.title,outline=payload.outline,selected_context_json=json.dumps(payload.selected_context,ensure_ascii=False))
    db.add(c);db.commit();db.refresh(c);return chapter_dict(c)

@router.patch("/admin/book-studio/chapters/{chapter_id}")
def update_chapter(chapter_id:int,payload:ChapterUpdate,db:Session=Depends(get_db),_:User=ADMIN):
    c=db.query(CustomBookChapter).filter_by(id=chapter_id).first()
    if not c:raise HTTPException(404,"Глава не найдена")
    data=payload.model_dump(exclude_unset=True)
    for k,v in data.items():
        if k=="selected_context":c.selected_context_json=json.dumps(v,ensure_ascii=False)
        elif k=="status":
            if v not in VALID_STATUSES:raise HTTPException(400,"Некорректный статус модерации")
            c.status=v
        else:setattr(c,k,v)
    db.commit();db.refresh(c);return chapter_dict(c)

@router.post("/admin/book-studio/chapters/{chapter_id}/generate-text")
def generate_text(chapter_id:int,payload:TextGeneration,db:Session=Depends(get_db),_:User=ADMIN):
    ai_ready(); c=db.query(CustomBookChapter).filter_by(id=chapter_id).first()
    if not c:raise HTTPException(404,"Глава не найдена")
    book=get_request_or_404(db,c.request_id)
    client_context=payload.selected_context or json.loads(c.selected_context_json or "{}")
    system=("Ты профессиональный литературный редактор и писатель. Создавай оригинальный художественный текст на русском языке. "
           "Строго следуй концепции заказчика, жанру, стилю, персонажам, канону и плану главы. Не меняй факты, имена, мотивации и события, "
           "которые уже утверждены. Не добавляй метакомментарии, заголовки-инструкции или объяснения. Выводи только текст главы.")
    # Only the administrator-selected client information is passed to the model.
    context={"book_identity":{"title":book.title},"chapter":{"number":c.chapter_number,"title":c.title,"outline":c.outline},"selected_client_context":client_context}
    user_prompt="Контекст проекта (используй только выбранные сведения):\n"+json.dumps(context,ensure_ascii=False,indent=2)+"\n\nИнструкции редактора:\n"+(payload.prompt or c.text_prompt or "Напиши полноценную главу, логично развивающую сюжет. Сохраняй литературный стиль и последовательность.")
    try:
        with httpx.Client(timeout=settings.book_ai_timeout_seconds) as client:
            r=client.post(settings.literouter_text_base_url.rstrip("/")+"/chat/completions",headers={"Authorization":"Bearer "+settings.literouter_api_key,"Content-Type":"application/json"},json={"model":settings.literouter_text_model,"messages":[{"role":"system","content":system},{"role":"user","content":user_prompt}],"temperature":payload.temperature,"max_tokens":payload.max_tokens})
        if r.status_code>=400:raise HTTPException(502,"LiteRouter text API: "+r.text[:1200])
        data=r.json();text=data["choices"][0]["message"]["content"]
        if isinstance(text,list):text="\n".join(str(x.get("text","")) for x in text if isinstance(x,dict))
        c.generated_text=text;c.text_prompt=payload.prompt;c.text_model=settings.literouter_text_model;c.status="text_generated";db.commit();db.refresh(c)
        return chapter_dict(c)
    except httpx.TimeoutException:raise HTTPException(504,"Текстовая генерация превысила время ожидания")
    except httpx.HTTPError as e:raise HTTPException(502,"Ошибка подключения к LiteRouter: "+str(e))

@router.post("/admin/book-studio/chapters/{chapter_id}/generate-image")
def generate_image(chapter_id:int,payload:ImageGeneration,db:Session=Depends(get_db),_:User=ADMIN):
    ai_ready();c=db.query(CustomBookChapter).filter_by(id=chapter_id).first()
    if not c:raise HTTPException(404,"Глава не найдена")
    if not settings.openrouter_api_key:raise HTTPException(503,"Не настроен OPENROUTER_API_KEY в backend/.env (для изображений)")
    try:
        with httpx.Client(timeout=settings.book_ai_timeout_seconds) as client:
            r=client.post(settings.openrouter_image_base_url.rstrip("/")+"/images",headers={"Authorization":"Bearer "+settings.openrouter_api_key,"Content-Type":"application/json","HTTP-Referer":"http://localhost","X-Title":"Bookstore Library System"},json={"model":settings.openrouter_image_model,"prompt":payload.prompt,"n":1,"aspect_ratio":{"1024x1536":"2:3","1536x1024":"3:2","1024x1024":"1:1","768x768":"1:1","512x512":"1:1"}[payload.size]})
        if r.status_code>=400:raise HTTPException(502,"LiteRouter image API: "+r.text[:1200])
        data=r.json();entry=(data.get("data") or data.get("images") or [{}])[0]
        if entry.get("b64_json"):url="data:image/png;base64,"+entry["b64_json"]
        elif entry.get("url"): 
            with httpx.Client(timeout=settings.book_ai_timeout_seconds) as client2: img=client2.get(entry["url"]);img.raise_for_status()
            mime=img.headers.get("content-type","image/png");url="data:"+mime+";base64,"+base64.b64encode(img.content).decode()
        else:raise HTTPException(502,"Провайдер не вернул изображение")
        c.image_prompt=payload.prompt;c.image_data_url=url;c.image_model=settings.openrouter_image_model;c.status="image_generated";db.commit();db.refresh(c);return chapter_dict(c)
    except httpx.TimeoutException:raise HTTPException(504,"Генерация изображения превысила время ожидания")
    except httpx.HTTPError as e:raise HTTPException(502,"Ошибка подключения к image API: "+str(e))
