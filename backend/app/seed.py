from app.db.session import SessionLocal, engine
from app.db.base import Base
from app.models import Author, Category, Publisher, Book, Role, User, Promotion, Collection, CollectionBook, Category
from app.core.security import hash_password
from app.core.config import settings
from app.models import Order, OrderItem, StockMovement, Review, CustomBookRequest, FeedbackMessage, DeliveryAssignment, DeliveryEvent
from datetime import datetime, timedelta
from sqlalchemy import inspect, text

# Backward-compatible SQLite schema migration before ORM queries.
def migrate_legacy_schema():
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if "delivery_assignments" in tables:
        existing = {c["name"] for c in inspector.get_columns("delivery_assignments")}
        additions = {
            "route_sequence": "INTEGER NULL",
            "route_batch_id": "VARCHAR(36) NULL",
        }
        with engine.begin() as conn:
            for name, definition in additions.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE delivery_assignments ADD COLUMN {name} {definition}"))

migrate_legacy_schema()
Base.metadata.create_all(bind=engine)

def ensure_demo_users(db):
    role_descriptions = {
        "admin": "Полный доступ к системе",
        "manager": "Управление каталогом и заказами",
        "customer": "Покупатель интернет-магазина",
        "courier": "Курьер службы доставки",
    }
    roles = {}
    for name, description in role_descriptions.items():
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=description)
            db.add(role); db.flush()
        roles[name] = role

    demo = [
        (settings.demo_admin_email, settings.demo_admin_password, "Администратор", "Демо", "admin"),
        (settings.demo_manager_email, settings.demo_manager_password, "Менеджер", "Демо", "manager"),
        (settings.demo_customer_email, settings.demo_customer_password, "Читатель", "Демо", "customer"),
        (settings.demo_courier_email, settings.demo_courier_password, "Курьер", "Демо", "courier"),
    ]
    for email, password, first, last, role_name in demo:
        user = db.query(User).filter(User.email == email.lower()).first()
        if not user:
            user = User(email=email.lower(), password_hash=hash_password(password),
                        first_name=first, last_name=last, is_active=True,
                        roles=[roles[role_name]])
            db.add(user)
        else:
            user.roles = [roles[role_name]]
    db.commit()

def ensure_engagement_demo(db):
    demo_promos=[("WELCOME10","Скидка 10% для новых читателей","percent",10,0,500),("READ150","Скидка 150 рублей на заказ от 1000","fixed",150,1000,100)]
    for code,desc,kind,value,minimum,cap in demo_promos:
        if not db.query(Promotion).filter_by(code=code).first():
            db.add(Promotion(code=code,description=desc,discount_type=kind,discount_value=value,minimum_order=minimum,max_uses=cap,is_active=True))
    db.flush()
    collection_specs=[("Книжная классика","classics-selection","Книги, к которым возвращаются",0),("Миры фантастики","fantasy-worlds","Путешествия в необычные миры",1),("Тайны и расследования","detective-stories","Истории для любителей загадок",2),("Большие путешествия","adventure-stories","Приключения, открытия и новые горизонты",3),("Книги для вдохновения","books-for-inspiration","Истории о мечте, выборе и взрослении",4),("Научная фантастика","science-fiction-selection","Будущее, космос и технологии",1)]
    for title,slug,desc,cat_index in collection_specs:
        col=db.query(Collection).filter_by(slug=slug).first()
        if not col:
            col=Collection(title=title,slug=slug,description=desc,is_active=True,sort_order=cat_index); db.add(col); db.flush()
        if db.query(CollectionBook).filter_by(collection_id=col.id).count()==0:
            category_names={0:["Классика","Роман"],1:["Фантастика"],2:["Детектив"],3:["Приключения"],4:["Классика","Роман","Философия"],5:["Фантастика"]}
            books=db.query(Book).join(Book.categories).filter(Category.name.in_(category_names.get(cat_index,["Классика"]))).all()
            for i,b in enumerate(books): db.add(CollectionBook(collection_id=col.id,book_id=b.id,sort_order=i))
    db.commit()

def ensure_admin_demo_data(db):
    """Idempotently add sample records for admin modules; marked by recognizable demo values."""
    customer=db.query(User).filter(User.email==settings.demo_customer_email.lower()).first()
    courier=db.query(User).filter(User.email==settings.demo_courier_email.lower()).first()
    admin=db.query(User).filter(User.email==settings.demo_admin_email.lower()).first()
    books=db.query(Book).order_by(Book.id).all()
    if not customer or not admin or not books:
        return
    # Inventory movements for dashboard and stock history
    if db.query(StockMovement).count()==0:
        for b in books[:5]:
            db.add(StockMovement(book_id=b.id,delta=10,resulting_stock=int(b.stock_quantity or 0),reason="Демо: первоначальная поставка",user_id=admin.id))
    # Orders: only create if no demo orders exist; don't overwrite real records
    if not db.query(Order).filter(Order.order_number.like("DEMO-%")).first():
        specs=[("DEMO-1001",0,2,"processing","courier"),("DEMO-1002",1,1,"confirmed","pickup"),("DEMO-1003",2,1,"shipped","courier"),("DEMO-1004",3,1,"completed","pickup"),("DEMO-1005",4,3,"new","courier")]
        created=[]
        for idx,(number,book_index,qty,status,method) in enumerate(specs):
            book=books[book_index%len(books)]; price=float(book.price or 0); subtotal=price*qty; fee=250 if method=="courier" else 0
            order=Order(order_number=number,user_id=customer.id,status=status,delivery_method=method,subtotal=subtotal,total=subtotal+fee,delivery_fee=fee,customer_name="Демо Читатель",phone="+7 900 000-00-00",email=customer.email,delivery_address="Москва, ул. Демонстрационная, д. 10",comment="Тестовый заказ для демонстрации админки",payment_method="upon_receipt",created_at=datetime.utcnow()-timedelta(days=idx+1))
            db.add(order);db.flush();db.add(OrderItem(order_id=order.id,book_id=book.id,title_snapshot=book.title,isbn_snapshot=book.isbn,price_snapshot=price,quantity=qty,line_total=price*qty));created.append(order)
        db.flush()
        if courier and not db.query(DeliveryAssignment).filter(DeliveryAssignment.order_id.in_([o.id for o in created])).first():
            for order in created:
                if order.delivery_method=="courier" and order.status in ("processing","shipped"):
                    assignment=DeliveryAssignment(order_id=order.id,courier_id=courier.id,assigned_by_id=admin.id,status="assigned" if order.status=="processing" else "delivered",assigned_at=order.created_at)
                    db.add(assignment);db.flush();db.add(DeliveryEvent(assignment_id=assignment.id,actor_id=admin.id,event_type="assigned",note="Демо: назначение курьера"))
    if db.query(FeedbackMessage).count()==0:
        for n,subject,msg,status in [("Анна Демонова","Вопрос по доставке","Подскажите, можно ли изменить адрес доставки после оформления?","new"),("Игорь Читатель","Предложение","Добавьте больше современной фантастики в каталог.","new"),("Мария","Благодарность","Спасибо за удобный сервис и подборку книг!","resolved")]:
            db.add(FeedbackMessage(name=n,email=f"{n.lower().replace(' ','')}@example.local",subject=subject,message=msg,status=status))
    if db.query(CustomBookRequest).filter(CustomBookRequest.title.like("ДЕМО:%")).count()==0:
        samples=[("ДЕМО: Хроники Севера","Фэнтези","Иллюстрированная проза",80,"История о хранителе древнего леса и исчезнувших рунах.","review"),("ДЕМО: Город после дождя","Детектив","Современная проза",40,"Детективная история о загадочных письмах.","in_progress"),("ДЕМО: Письма к звёздам","Научная фантастика","Роман",120,"Путешествие исследовательницы к далёкой планете.","completed")]
        for title,genre,style,pages,synopsis,status in samples:
            db.add(CustomBookRequest(user_id=customer.id,customer_name="Демо Читатель",customer_email=customer.email,title=title,genre=genre,style=style,pages=pages,prompt="Демо-проект для проверки админского раздела",synopsis=synopsis,world_description="Демонстрационный мир",audience="Для широкого круга читателей",price=3500,status=status,payment_status="paid" if status=="completed" else "unpaid",sample_e_book=True,full_e_book=status=="completed",printed_book=status=="completed"))
    if db.query(Review).count()==0:
        for idx,b in enumerate(books[:5]):
            db.add(Review(user_id=customer.id,book_id=b.id,rating=5 if idx%2==0 else 4,title="Демо-отзыв",body=f"Понравилась книга «{b.title}». Запись добавлена для демонстрации модерации.",status="pending" if idx==0 else "published",verified_purchase=idx>1))
    db.commit()


def seed():
    db = SessionLocal()
    try:
        ensure_demo_users(db)
        if db.query(Book).count() > 0:
            ensure_engagement_demo(db)
            ensure_admin_demo_data(db)
            print("Catalog seed skipped: books already exist. Demo users, promos, collections and admin test data ensured.")
            return
        authors_data = [
            "Антуан де Сент-Экзюпери", "Михаил Булгаков", "Фрэнк Герберт",
            "Фёдор Достоевский", "Джордж Оруэлл", "Рэй Брэдбери",
            "Александр Пушкин", "Агата Кристи", "Джейн Остин",
            "Лев Толстой", "Жюль Верн", "Артур Конан Дойл",
        ]
        authors = {name: Author(full_name=name) for name in authors_data}
        db.add_all(authors.values())
        categories_data = [
            ("Классика", "classics"), ("Фантастика", "science-fiction"),
            ("Детектив", "detective"), ("Роман", "novel"),
            ("Приключения", "adventure"), ("Философия", "philosophy"),
        ]
        categories = {name: Category(name=name, slug=slug) for name, slug in categories_data}
        db.add_all(categories.values())
        publisher = Publisher(name="Книжный дом", city="Москва")
        db.add(publisher); db.flush()
        book_rows = [
            ("Маленький принц", authors_data[0], "Классика", 590, 18, 1943, 96),
            ("Мастер и Маргарита", authors_data[1], "Классика", 740, 12, 1967, 480),
            ("Дюна", authors_data[2], "Фантастика", 890, 9, 1965, 688),
            ("Преступление и наказание", authors_data[3], "Классика", 680, 14, 1866, 672),
            ("1984", authors_data[4], "Фантастика", 620, 20, 1949, 328),
            ("451 градус по Фаренгейту", authors_data[5], "Фантастика", 560, 15, 1953, 256),
            ("Евгений Онегин", authors_data[6], "Классика", 510, 11, 1833, 224),
            ("Убийство в Восточном экспрессе", authors_data[7], "Детектив", 650, 8, 1934, 288),
            ("Гордость и предубеждение", authors_data[8], "Роман", 610, 13, 1813, 432),
            ("Война и мир", authors_data[9], "Классика", 1290, 6, 1869, 1225),
            ("Двадцать тысяч лье под водой", authors_data[10], "Приключения", 720, 10, 1870, 512),
            ("Собака Баскервилей", authors_data[11], "Детектив", 570, 17, 1902, 256),
        ]
        for title, author_name, category_name, price, stock, year, pages in book_rows:
            db.add(Book(title=title, price=price, stock_quantity=stock, publication_year=year, pages=pages,
                publisher=publisher, authors=[authors[author_name]], categories=[categories[category_name]],
                description=f"Демонстрационная карточка книги «{title}»."))
        db.commit()
        ensure_engagement_demo(db)
        ensure_admin_demo_data(db)
        print(f"Seed complete: {len(book_rows)} books, demo users, promos, collections and admin test data.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
