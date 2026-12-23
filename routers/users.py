"""Защищённые эндпоинты пользователей."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from database import get_db
from dependencies import get_current_user, require_role
from models import Role, User
from schemas import UserCreate, UserOut, UserUpdate
from security import hash_password

router = APIRouter(prefix="/users", tags=["Пользователи"])


def user_with_role(db: Session, user_id: int) -> User | None:
    return db.scalar(
        select(User)
        .options(selectinload(User.role))
        .where(User.id == user_id)
    )


def get_role_or_400(db: Session, name: str) -> Role:
    role = db.scalar(select(Role).where(Role.name == name))
    if role is None:
        raise HTTPException(status_code=400, detail=f"Роли «{name}» не существует")
    return role


@router.get("/me", response_model=UserOut)
def read_me(user: User = Depends(get_current_user)):
    """Данные текущего авторизованного пользователя."""
    return user


@router.get("/", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_role("админ")),
):
    """Список всех пользователей — только для роли «админ»."""
    return db.scalars(select(User).options(selectinload(User.role))).all()


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    user = user_with_role(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return user


@router.post(
    "/",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("админ")),
):
    """Создать пользователя с указанной ролью — только для «админ»."""
    if db.scalar(select(User).where(User.username == data.username)):
        raise HTTPException(status_code=400, detail="Логин занят")
    role = get_role_or_400(db, data.role)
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


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("админ")),
):
    """Обновить данные пользователя — только для «админ»."""
    user = user_with_role(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    changed = data.model_dump(exclude_unset=True)
    if "password" in changed:
        user.hashed_password = hash_password(changed.pop("password"))
    if "role" in changed:
        user.role = get_role_or_400(db, changed.pop("role"))
    for key, value in changed.items():
        setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("админ")),
):
    """Удалить пользователя — только для «админ»."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    db.delete(user)
    db.commit()
    return {"message": f"Пользователь с id={user_id} удалён"}
