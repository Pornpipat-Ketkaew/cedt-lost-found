from conftest import image_bytes


def test_create_needs_login(client):
    response = client.post("/posts", json={"type": "LOST", "title": "Phone", "detail": "x", "category": "electronics", "place": "ENG3"})
    assert response.status_code == 401


def test_secret_detail_is_only_shown_to_the_poster(client, register, make_post):
    finder = register("finder")
    other = register("other")
    post = make_post(finder, secret_detail="A cat photo inside")

    assert post["secret_detail"] == "A cat photo inside" and post["is_owner"] is True
    for headers in (other, {}):
        seen = client.get(f"/posts/{post['id']}", headers=headers).json()
        assert seen["secret_detail"] is None and seen["is_owner"] is False
    listing = client.get("/posts").json()["items"][0]
    assert "secret_detail" not in listing


def test_lost_posts_cannot_have_a_secret(client, register, make_post):
    headers = register("moo")
    response = client.post(
        "/posts",
        json={"type": "LOST", "title": "Blue bottle", "detail": "x", "category": "bottle", "place": "ENG4", "secret_detail": "hmm"},
        headers=headers,
    )
    assert response.status_code == 422
    lost = make_post(headers, type="LOST")
    assert client.patch(f"/posts/{lost['id']}", json={"secret_detail": "x"}, headers=headers).status_code == 422


def test_invalid_values_are_rejected(client, register):
    headers = register("moo")
    base = {"type": "FOUND", "title": "Wallet", "detail": "x", "category": "wallet", "place": "ENG4"}
    for bad in ({"type": "MAYBE"}, {"category": "dragon"}, {"title": "  "}, {"hacker": True}):
        assert client.post("/posts", json={**base, **bad}, headers=headers).status_code == 422


def test_list_is_newest_first_with_paging(client, register, make_post):
    headers = register("moo")
    for i in range(5):
        make_post(headers, title=f"Item number {i}")
    page = client.get("/posts", params={"limit": 2, "offset": 1}).json()
    assert page["total"] == 5
    assert [p["title"] for p in page["items"]] == ["Item number 3", "Item number 2"]


def test_search_and_filters(client, register, make_post):
    headers = register("moo")
    make_post(headers, title="Black leather wallet", category="wallet")
    make_post(headers, type="LOST", title="AirPods Pro case", category="electronics", place="Library 2F")
    make_post(headers, title="100% cotton hoodie", category="clothing")

    def titles(**params):
        return [p["title"] for p in client.get("/posts", params=params).json()["items"]]

    assert titles(q="WALLET black") == ["Black leather wallet"]
    assert titles(q="library") == ["AirPods Pro case"]  # searches the place too
    assert titles(type="LOST") == ["AirPods Pro case"]
    assert titles(category="clothing") == ["100% cotton hoodie"]
    assert titles(q="100%") == ["100% cotton hoodie"]
    assert titles(q="%") == ["100% cotton hoodie"]  # % is a normal character, not a wildcard


def test_mark_returned_and_status_filter(client, register, make_post):
    owner, stranger = register("owner"), register("stranger")
    post = make_post(owner)
    assert client.patch(f"/posts/{post['id']}/returned", headers=stranger).status_code == 403
    response = client.patch(f"/posts/{post['id']}/returned", headers=owner)
    assert response.json()["status"] == "returned" and response.json()["returned_at"]
    assert client.get("/posts").json()["total"] == 0
    assert client.get("/posts", params={"status": "returned"}).json()["total"] == 1
    assert client.get("/posts", params={"status": "all"}).json()["total"] == 1


def test_staff_can_close_and_delete_any_post(client, register, make_post):
    post = make_post(register("moo"))
    ta = register("ta", email="ta@chula.ac.th")
    assert client.patch(f"/posts/{post['id']}/returned", headers=ta).status_code == 200
    assert client.delete(f"/posts/{post['id']}", headers=ta).status_code == 204
    assert client.get(f"/posts/{post['id']}").status_code == 404


def test_edit_post(client, register, make_post):
    owner, stranger = register("owner"), register("stranger")
    post = make_post(owner, pickup_point="CEDT office")
    assert client.patch(f"/posts/{post['id']}", json={"title": "Hacked"}, headers=stranger).status_code == 403
    edited = client.patch(f"/posts/{post['id']}", json={"title": "Brown wallet", "pickup_point": ""}, headers=owner).json()
    assert edited["title"] == "Brown wallet" and edited["pickup_point"] is None


def test_photo_upload_is_cleaned_and_served(client, register, make_post):
    owner = register("owner")
    post = make_post(owner)
    response = client.post(
        f"/posts/{post['id']}/photo", files={"photo": ("wallet.png", image_bytes("PNG", (3000, 1500)), "image/png")}, headers=owner
    )
    assert response.status_code == 200
    url = response.json()["photo_url"]
    assert url.startswith("/photos/posts/") and url.endswith(".jpg")

    served = client.get(url)
    assert served.status_code == 200
    from io import BytesIO

    from PIL import Image

    image = Image.open(BytesIO(served.content))
    assert image.format == "JPEG" and max(image.size) == 1280  # shrunk


def test_fake_images_are_refused(client, register, make_post):
    owner = register("owner")
    post = make_post(owner)
    response = client.post(
        f"/posts/{post['id']}/photo", files={"photo": ("virus.jpg", b"definitely not an image", "image/jpeg")}, headers=owner
    )
    assert response.status_code == 400


def test_missing_post_is_404(client, register):
    headers = register("moo")
    assert client.get("/posts/999").status_code == 404
    assert client.patch("/posts/999/returned", headers=headers).status_code == 404


def test_unknown_photo_is_404(client):
    assert client.get("/photos/posts/nope.jpg").status_code == 404
