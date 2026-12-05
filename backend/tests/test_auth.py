def test_register_returns_token_and_hides_password(client):
    response = client.post(
        "/auth/register",
        json={"name": "Moo", "email": "Moo@Student.Chula.ac.th", "password": "password123", "student_id": "6833000021"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["user"]["email"] == "moo@student.chula.ac.th"  # stored in lower case
    assert body["user"]["role"] == "student"
    assert "password" not in str(body) and "password_hash" not in body["user"]


def test_login_with_correct_and_wrong_password(client, register):
    register("moo")
    ok = client.post("/auth/login", data={"username": "moo@student.chula.ac.th", "password": "password123"})
    assert ok.status_code == 200

    wrong = client.post("/auth/login", data={"username": "moo@student.chula.ac.th", "password": "nope-nope"})
    unknown = client.post("/auth/login", data={"username": "ghost@student.chula.ac.th", "password": "password123"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()  # never reveal which emails exist


def test_duplicate_email_and_student_id_are_refused(client, register):
    register("moo", student_id="6833000021")
    same_email = client.post("/auth/register", json={"name": "x", "email": "moo@student.chula.ac.th", "password": "password123"})
    same_id = client.post(
        "/auth/register",
        json={"name": "x", "email": "x@student.chula.ac.th", "password": "password123", "student_id": "6833000021"},
    )
    assert same_email.status_code == 409 and "email" in same_email.json()["detail"]
    assert same_id.status_code == 409 and "student ID" in same_id.json()["detail"]


def test_weak_input_is_rejected(client):
    short_password = client.post("/auth/register", json={"name": "a", "email": "a@b.co", "password": "123"})
    bad_email = client.post("/auth/register", json={"name": "a", "email": "not-an-email", "password": "password123"})
    bad_student_id = client.post(
        "/auth/register", json={"name": "a", "email": "a@b.co", "password": "password123", "student_id": "12ab"}
    )
    assert short_password.status_code == bad_email.status_code == bad_student_id.status_code == 422


def test_me_needs_a_valid_token(client, register):
    headers = register("moo")
    assert client.get("/auth/me", headers=headers).json()["name"] == "moo"
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_update_profile(client, register):
    headers = register("moo")
    response = client.patch("/auth/me", json={"discord": "moo.dev"}, headers=headers)
    assert response.json()["discord"] == "moo.dev"


def test_staff_role_comes_from_settings(client, register):
    headers = register("ta", email="ta@chula.ac.th")
    assert client.get("/auth/me", headers=headers).json()["role"] == "staff"


def test_email_domain_rule(client, monkeypatch):
    import config

    monkeypatch.setattr(config, "ALLOWED_EMAIL_DOMAINS", {"student.chula.ac.th"})
    outside = client.post("/auth/register", json={"name": "a", "email": "a@gmail.com", "password": "password123"})
    inside = client.post("/auth/register", json={"name": "a", "email": "a@student.chula.ac.th", "password": "password123"})
    assert outside.status_code == 400
    assert inside.status_code == 201


def test_database_url_from_hosting_is_converted(monkeypatch):
    import importlib

    import config

    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@host.neon.tech/db?sslmode=require")
    importlib.reload(config)
    assert config.DATABASE_URL == "postgresql+psycopg://u:p@host.neon.tech/db?sslmode=require"
    monkeypatch.undo()
    importlib.reload(config)


def test_delete_account_removes_everything(client, register, make_post):
    moo, other = register("moo"), register("other")
    post = make_post(moo)
    others_post = make_post(other)
    client.post(f"/posts/{others_post['id']}/claims", json={"message": "This one is mine, really."}, headers=moo)
    client.post(f"/posts/{post['id']}/claims", json={"message": "Nope, that one is mine."}, headers=other)

    assert client.delete("/auth/me", headers=moo).status_code == 204
    assert client.get("/auth/me", headers=moo).status_code == 401
    assert client.get(f"/posts/{post['id']}").status_code == 404
    assert client.get(f"/posts/{others_post['id']}/claims", headers=other).json() == []
    assert client.get("/me/claims", headers=other).json() == []


def test_staff_list_applies_at_next_login(client, register, monkeypatch):
    import config

    register("newta")
    monkeypatch.setattr(config, "STAFF_EMAILS", {"newta@student.chula.ac.th"})
    login = client.post("/auth/login", data={"username": "newta@student.chula.ac.th", "password": "password123"})
    assert login.json()["user"]["role"] == "staff"
