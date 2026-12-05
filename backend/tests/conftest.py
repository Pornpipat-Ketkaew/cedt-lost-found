"""Shared test setup.

Tests use the database in TEST_DATABASE_URL (PostgreSQL in CI), or a
throwaway SQLite file if it isn't set, so `pytest` works with no setup.
Every test starts with empty tables.
"""
import os
import sys
import tempfile
from io import BytesIO
from pathlib import Path

import pytest

_tmp = Path(tempfile.mkdtemp(prefix="lostfound-tests-"))
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{_tmp / 'test.db'}")
os.environ["UPLOAD_DIR"] = str(_tmp / "uploads")
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["STAFF_EMAILS"] = "ta@chula.ac.th"
os.environ["ALLOWED_EMAIL_DOMAINS"] = ""

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from database import Base, engine  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture(autouse=True)
def empty_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def register(client):
    """register("moo") creates a user and returns auth headers for them."""

    def _register(name: str, email: str | None = None, **extra) -> dict:
        body = {"name": name, "email": email or f"{name}@student.chula.ac.th", "password": "password123"}
        body.update(extra)
        response = client.post("/auth/register", json=body)
        assert response.status_code == 201, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _register


@pytest.fixture
def make_post(client):
    def _make_post(headers: dict, **fields) -> dict:
        body = {
            "type": "FOUND",
            "title": "Black leather wallet",
            "detail": "Found under a desk after the afternoon lab.",
            "category": "wallet",
            "place": "ENG4 room 301",
        }
        body.update(fields)
        response = client.post("/posts", json=body, headers=headers)
        assert response.status_code == 201, response.text
        return response.json()

    return _make_post


def image_bytes(fmt: str = "PNG", size=(40, 30)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, (220, 90, 140)).save(buffer, fmt)
    return buffer.getvalue()
