"""Зависимости авторизации: get_current_user и require_role."""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from database import get_db
from models import User
from security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Проверяет access-токен из заголовка Authorization: Bearer ..."""
    try:
        payload = decode_token(token, "access")
    except jwt.ExpiredSignatureError as exc:
        raise unauthorized("Срок действия токена истёк") from exc
    except jwt.InvalidTokenError as exc:
        raise unauthorized("Неверный токен") from exc

    user = db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise unauthorized("Пользователь не найден или деактивирован")
    return user


def require_role(*roles: str):
    """Пропускает только пользователей с одной из указанных ролей (иначе 403)."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role_name not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав",
            )
        return user

    return checker
