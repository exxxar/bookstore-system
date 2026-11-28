from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Optional

def validate_email_address(value: str) -> str:
    value=value.strip().lower()
    if not value or "@" not in value or " " in value:
        raise ValueError("Некорректный email")
    username,domain=value.rsplit("@",1)
    if not username or not domain or "." not in domain or domain.startswith(".") or domain.endswith(".") or ".." in value:
        raise ValueError("Некорректный email")
    return value

class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8,max_length=128)
    first_name: str = Field(default="",max_length=100)
    last_name: str = Field(default="",max_length=100)
    @field_validator("email")
    @classmethod
    def email_valid(cls,v): return validate_email_address(v)

class LoginRequest(BaseModel):
    email: str
    password: str
    @field_validator("email")
    @classmethod
    def email_valid(cls,v): return validate_email_address(v)

class UserRead(BaseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    phone: Optional[str]
    is_active: bool
    roles: list[str]
    model_config=ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str="bearer"
    expires_in: int
    user: UserRead

class ProfileUpdate(BaseModel):
    first_name: str=Field(default="",max_length=100)
    last_name: str=Field(default="",max_length=100)
    phone: Optional[str]=Field(default=None,max_length=40)

class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str=Field(min_length=8,max_length=128)
