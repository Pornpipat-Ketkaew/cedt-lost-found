"""Email verification, staff rights and rate limits."""
from datetime import datetime, timedelta, timezone

import config
import mailer
from database import SessionLocal
from models import User


def _signup(client, email="new@student.chula.ac.th"):
    response = client.post("/auth/register", json={"name": "New", "email": email, "password": "password123"})
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}, response.json()["user"]


def test_sign_up_emails_a_code_and_starts_unverified(client):
    _, user = _signup(client)
    assert user["email_verified"] is False
    assert user["needs_verification"] is True
    assert len(mailer.console_outbox["new@student.chula.ac.th"]) == 6


def test_unverified_user_cannot_post_or_claim(client, register, make_post):
    headers, _ = _signup(client)
    body = {"type": "LOST", "title": "Blue umbrella", "detail": "Left it in ENG3.", "category": "other", "place": "ENG3"}
    assert client.post("/posts", json=body, headers=headers).status_code == 403

    post = make_post(register("finder"))
    claim = client.post(f"/posts/{post['id']}/claims", json={"message": "It's mine, it has a sticker."}, headers=headers)
    assert claim.status_code == 403


def test_right_code_verifies(client):
    headers, _ = _signup(client)
    code = mailer.console_outbox["new@student.chula.ac.th"]
    response = client.post("/auth/verify", json={"code": code}, headers=headers)
    assert response.status_code == 200
    assert response.json()["user"]["email_verified"] is True
    assert client.get("/auth/me", headers=headers).json()["needs_verification"] is False


def test_staff_email_is_not_staff_until_verified(client):
    """The old bug: registering a TA's address was enough to become staff."""
    headers, user = _signup(client, "ta@chula.ac.th")
    assert user["role"] == "student"
    code = mailer.console_outbox["ta@chula.ac.th"]
    verified = client.post("/auth/verify", json={"code": code}, headers=headers).json()
    assert verified["user"]["role"] == "staff"


def test_staff_needs_verification_even_when_emails_are_off(client, monkeypatch):
    monkeypatch.setattr(config, "EMAIL_VERIFICATION", False)
    headers, user = _signup(client, "ta@chula.ac.th")
    assert user["needs_verification"] is False  # can use the site...
    assert user["role"] == "student"  # ...but is not staff without a proven email
    body = {"type": "LOST", "title": "Blue umbrella", "detail": "Left it in ENG3.", "category": "other", "place": "ENG3"}
    assert client.post("/posts", json=body, headers=headers).status_code == 201


def test_five_wrong_codes_lock_the_code(client):
    headers, _ = _signup(client)
    real = mailer.console_outbox["new@student.chula.ac.th"]
    wrong = "000000" if real != "000000" else "111111"
    for _ in range(5):
        assert client.post("/auth/verify", json={"code": wrong}, headers=headers).status_code == 400
    # Even the right code no longer works: the user must ask for a new one.
    assert client.post("/auth/verify", json={"code": real}, headers=headers).status_code == 429


def test_expired_code_is_refused(client):
    headers, _ = _signup(client)
    with SessionLocal() as db:
        user = db.query(User).filter_by(email="new@student.chula.ac.th").one()
        user.verify_code_expires = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    code = mailer.console_outbox["new@student.chula.ac.th"]
    assert client.post("/auth/verify", json={"code": code}, headers=headers).status_code == 400


def test_new_code_has_a_one_minute_cooldown(client):
    headers, _ = _signup(client)
    assert client.post("/auth/verify/send", headers=headers).status_code == 429
    with SessionLocal() as db:
        user = db.query(User).filter_by(email="new@student.chula.ac.th").one()
        user.verify_code_sent_at = datetime.now(timezone.utc) - timedelta(minutes=2)
        db.commit()
    old = mailer.console_outbox["new@student.chula.ac.th"]
    assert client.post("/auth/verify/send", headers=headers).status_code == 204
    new = mailer.console_outbox["new@student.chula.ac.th"]
    assert client.post("/auth/verify", json={"code": new}, headers=headers).status_code == 200
    assert len(old) == len(new) == 6


def test_code_must_be_six_digits(client):
    headers, _ = _signup(client)
    assert client.post("/auth/verify", json={"code": "12ab56"}, headers=headers).status_code == 422


def test_failed_logins_are_limited_per_account(client, register):
    register("moo")
    for _ in range(10):
        bad = client.post("/auth/login", data={"username": "moo@student.chula.ac.th", "password": "wrong-password"})
        assert bad.status_code == 401
    blocked = client.post("/auth/login", data={"username": "moo@student.chula.ac.th", "password": "password123"})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_successful_login_resets_the_count(client, register):
    register("moo")
    for _ in range(9):
        client.post("/auth/login", data={"username": "moo@student.chula.ac.th", "password": "wrong-password"})
    assert client.post("/auth/login", data={"username": "moo@student.chula.ac.th", "password": "password123"}).status_code == 200
    for _ in range(9):
        client.post("/auth/login", data={"username": "moo@student.chula.ac.th", "password": "wrong-password"})
    assert client.post("/auth/login", data={"username": "moo@student.chula.ac.th", "password": "password123"}).status_code == 200


def test_sign_ups_are_limited_per_ip(client):
    for i in range(10):
        _signup(client, f"user{i}@student.chula.ac.th")
    extra = client.post("/auth/register", json={"name": "X", "email": "x@student.chula.ac.th", "password": "password123"})
    assert extra.status_code == 429
