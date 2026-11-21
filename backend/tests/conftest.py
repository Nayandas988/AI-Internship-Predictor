
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"


# import sys
# from pathlib import Path

# PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# Make both application packages importable during pytest collection.
for directory in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if directory not in sys.path:
        sys.path.insert(0, directory)

from app.core.redis import redis_client
from app.database.connection import engine, get_db
from app.main import app


@pytest.fixture(autouse=True)
def isolate_redis_rate_limits():
    """Clear only rate-limit keys before and after every test."""

    def clear_rate_limit_keys():
        for key in redis_client.scan_iter(match="rate-limit:*"):
            redis_client.delete(key)

    clear_rate_limit_keys()

    try:
        yield
    finally:
        clear_rate_limit_keys()


@pytest.fixture
def client():
    """Provide a test client with an isolated database transaction."""

    connection = engine.connect()
    transaction = connection.begin()

    def override_get_db():
        session = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield session
        finally:
            session.close()

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override

        transaction.rollback()
        connection.close()


@pytest.fixture
def db_session():
    """Provide a direct SQLAlchemy session isolated by an outer transaction."""

    connection = engine.connect()
    transaction = connection.begin()

    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def auth_client(client):
    """Alias for tests that use the authentication API."""

    return client
