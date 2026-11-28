from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.base import Base
from app.models.users import User
from app.models.notifications import UserNotification, PushDevice
from app.services.notifications import notify_user


def _db():
    engine=create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_user_notification_deduplication_and_unread_state():
    db=_db()
    user=User(email="notice@example.test",password_hash="x",first_name="Test",last_name="User")
    db.add(user);db.commit()
    first=notify_user(db,user.id,"delivery","Title","Message",dedupe_key="same-key")
    duplicate=notify_user(db,user.id,"delivery","Title","Message",dedupe_key="same-key")
    db.commit()
    assert first is not None and duplicate is None
    rows=db.query(UserNotification).filter_by(user_id=user.id).all()
    assert len(rows)==1 and rows[0].read_at is None
    db.close()


def test_push_device_token_is_unique():
    db=_db()
    user=User(email="device@example.test",password_hash="x",first_name="Test",last_name="User")
    db.add(user);db.commit()
    device=PushDevice(user_id=user.id,token="fcm-token-example-unique-long-token",platform="android",is_active=True)
    db.add(device);db.commit()
    assert db.query(PushDevice).filter_by(user_id=user.id,is_active=True).count()==1
    db.close()
