"""Pydantic-схемы запросов и ответов (пароль никогда не возвращается в ответе)."""

from pydantic import BaseModel, ConfigDict, Field


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    username: str
    role_id: int
    role: RoleOut
    is_active: bool


class UserCreate(BaseModel):
    """Создание пользователя администратором (POST /users)."""

    name: str
    username: str
    password: str = Field(min_length=6)
    role: str = "пользователь"


class UserRegister(BaseModel):
    """Саморегистрация (POST /auth/register), роль всегда 'пользователь'."""

    name: str
    username: str
    password: str = Field(min_length=6)


class UserUpdate(BaseModel):
    """Частичное обновление пользователя (PUT /users/{user_id})."""

    name: str | None = None
    username: str | None = None
    password: str | None = Field(default=None, min_length=6)
    role: str | None = None
    is_active: bool | None = None


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AccessToken(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str
