"""Аутентификация: регистрация, вход, refresh и logout."""

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from dependencies import unauthorized
from models import RefreshToken, Role, User
from schemas import RefreshRequest, Token, UserOut, UserRegister
from security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Авторизация"])


def get_role(db: Session, name: str) -> Role:
    role = db.scalar(select(Role).where(Role.name == name))
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Роли «{name}» не существует",
        )
    return role


def issue_tokens(db: Session, user: User) -> Token:
    """Выдаёт пару access + refresh и сохраняет refresh в БД для отзыва."""
    access = create_access_token(user.id, user.role_name)
    refresh, jti, expires_at = create_refresh_token(user.id)
    db.add(
        RefreshToken(
            jti=jti, user_id=user.id, expires_at=expires_at, revoked=False
        )
    )
    db.commit()
    return Token(access_token=access, refresh_token=refresh)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
)
def register(data: UserRegister, db: Session = Depends(get_db)):
    """Регистрация нового пользователя с ролью «пользователь»."""
    if db.scalar(select(User).where(User.username == data.username)):
        raise HTTPException(status_code=400, detail="Логин занят")
    role = get_role(db, "пользователь")
    user = User(
        name=data.name,
        username=data.username,
        hashed_password=hash_password(data.password),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Вход по логину и паролю (form-data), выдаёт access и refresh токены."""
    user = db.scalar(select(User).where(User.username == form.username))
    if (
        user is None
        or not user.is_active
        or not verify_password(form.password, user.hashed_password)
    ):
        raise unauthorized("Неверный логин или пароль")
    return issue_tokens(db, user)


@router.post("/refresh", response_model=Token)
def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    """Обменя действующий refresh-токен на новую пару токенов (ротация)."""
    try:
        payload = decode_token(data.refresh_token, "refresh")
    except jwt.ExpiredSignatureError as exc:
        raise unauthorized("Срок refresh-токена истёк") from exc
    except jwt.InvalidTokenError as exc:
        raise unauthorized("Неверный refresh-токен") from exc

    record = db.scalar(
        select(RefreshToken).where(RefreshToken.jti == payload["jti"])
    )
    if record is None or not record.is_valid:
        raise unauthorized("Refresh-токен отозван")

    user = db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise unauthorized("Пользователь не найден или деактивирован")

    record.revoked = True
    db.commit()
    return issue_tokens(db, user)


@router.post("/logout")
def logout(data: RefreshRequest, db: Session = Depends(get_db)):
    """Выход из системы: отзываем refresh-токен в БД."""
    try:
        payload = decode_token(data.refresh_token, "refresh")
    except jwt.InvalidTokenError as exc:
        raise unauthorized("Неверный refresh-токен") from exc

    record = db.scalar(
        select(RefreshToken).where(RefreshToken.jti == payload["jti"])
    )
    if record is None:
        raise unauthorized("Токен не найден")
    if not record.revoked:
        record.revoked = True
        db.commit()
    return {"message": "Выход выполнен, refresh-токен отозван"}
