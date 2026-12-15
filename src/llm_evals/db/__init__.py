"""Persistencia en SQLite de runs y executions."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base


def make_engine(db_path: str | Path = "llm_evals.db"):
    url = f"sqlite:///{db_path}" if not str(db_path).startswith("sqlite:") else str(db_path)
    return create_engine(url, connect_args={"check_same_thread": False})


def init_db(db_path: str | Path = "llm_evals.db") -> None:
    engine = make_engine(db_path)
    Base.metadata.create_all(bind=engine)


def session_factory(db_path: str | Path = "llm_evals.db") -> sessionmaker:
    engine = make_engine(db_path)
    return sessionmaker(
        bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
    )


def get_session(db_path: str | Path = "llm_evals.db") -> Generator[Session, None, None]:
    factory = session_factory(db_path)
    session = factory()
    try:
        yield session
    finally:
        session.close()
