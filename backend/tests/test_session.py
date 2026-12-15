from unittest.mock import Mock

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.session import SessionLocal, engine


@pytest.fixture
def db_session(monkeypatch):
    session = SessionLocal()
    close_spy = Mock(wraps=session.close)
    monkeypatch.setattr(session, "close", close_spy)
    try:
        yield session
    finally:
        session.close()
        close_spy.assert_called_once_with()


def test_engine_uses_configured_database_url() -> None:
    assert isinstance(engine, Engine)
    assert engine.url == settings.DATABASE_URL


def test_session_local_is_a_session_factory() -> None:
    assert isinstance(SessionLocal, sessionmaker)


def test_session_local_creates_sqlalchemy_session(db_session: Session) -> None:
    assert isinstance(db_session, Session)


def test_session_is_closed_during_fixture_cleanup(db_session: Session) -> None:
    # The fixture verifies close() is called during teardown.
    assert isinstance(db_session, Session)
