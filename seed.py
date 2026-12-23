"""Заполнение справочника ролей (3 роли из методических указаний)."""

from sqlalchemy import select

from database import DBSettings
from models import Role

ROLES = ("пользователь", "админ", "помощник")


def main() -> None:
    with DBSettings.get_session() as session:
        existing = set(session.scalars(select(Role.name)).all())
        for name in ROLES:
            if name not in existing:
                session.add(Role(name=name))
        session.commit()
    print("Роли готовы:", ", ".join(ROLES))


if __name__ == "__main__":
    main()
