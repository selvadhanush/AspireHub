import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# SQLite for structured data (users, chat sessions/messages, document ownership).
# Chroma remains the vector store; this is a separate, deliberately simple
# persistence layer for the app's first accounts/history feature. No Alembic
# in this pass -- `Base.metadata.create_all` is enough for local/dev scope.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./aspirehub.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    # Import models here (not at module top) so they register on Base's
    # metadata before create_all runs, without creating an import cycle
    # between db.py and models/*.py.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
