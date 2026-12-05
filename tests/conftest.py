import os
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_b2b_lead.db"

from app.main import app
from app.api.deps import get_db
from app.db.session import SessionLocal, engine
from app.models.base import Base

Base.metadata.create_all(bind=engine)


def override_get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_db():
    yield
    engine.dispose()
    try:
        os.remove("test_b2b_lead.db")
    except (FileNotFoundError, PermissionError):
        pass


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client