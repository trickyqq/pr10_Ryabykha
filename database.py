"""Подключение к PostgreSQL и зависимость сессии (п. 6 методички по ORM)."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class DBSettings:
    @staticmethod
    def get_session() -> Session:
        return SessionLocal()


def get_db() -> Generator[Session, None, None]:
    """Открывает сессию на время запроса и гарантированно закрывает её."""
    session = DBSettings.get_session()
    try:
        yield session
    finally:
        session.close()
