"""
Shared pytest fixtures for the URL Shortener test suite.

Provides:
  - In-memory SQLite database per test
  - Database session wired into FastAPI dependency override
  - FastAPI TestClient with follow_redirects=False
  - Helpers to seed URL and referrer records directly
"""

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from src.database import Base, get_db
from src.main import app
from src.models.url import ShortenedURL
from src.models.referrer import ReferrerStat


# In-memory SQLite — use StaticPool so the same connection is reused,
# keeping the in-memory database alive across the session.
from sqlalchemy.pool import StaticPool

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)


@pytest.fixture(autouse=True)
def setup_database():
    """Create all tables before each test, drop after."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db(setup_database):
    """Yield a database session bound to the test engine."""
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    """FastAPI TestClient with get_db overridden to use the test session."""

    def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    # raise_server_exceptions=True so test failures surface clearly
    with TestClient(app, follow_redirects=False, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def seed_url(db):
    """Factory fixture to seed a ShortenedURL record directly."""

    def _seed(
        short_code: str,
        original_url: str,
        expires_at=None,
        click_count: int = 0,
        last_accessed_at=None,
        is_active: bool = True,
    ) -> ShortenedURL:
        record = ShortenedURL(
            short_code=short_code,
            original_url=original_url,
            expires_at=expires_at,
            click_count=click_count,
            last_accessed_at=last_accessed_at,
            is_active=is_active,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    return _seed


@pytest.fixture
def seed_referrer(db):
    """Factory fixture to seed a ReferrerStat record directly."""

    def _seed(url_id: int, referrer: str = None, count: int = 1) -> ReferrerStat:
        record = ReferrerStat(url_id=url_id, referrer=referrer, count=count)
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    return _seed
