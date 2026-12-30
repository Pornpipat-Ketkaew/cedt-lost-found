from database import get_db
from main import app


def test_api_answers_carry_security_headers(client):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]


def test_docs_page_still_works(client):
    response = client.get("/docs")
    assert response.status_code == 200
    assert "Content-Security-Policy" not in response.headers


def test_health_check_does_not_use_the_database(client):
    def no_database():
        raise AssertionError("/health must not open a database session")

    app.dependency_overrides[get_db] = no_database
    try:
        assert client.get("/health").json() == {"status": "ok"}
    finally:
        app.dependency_overrides.clear()
