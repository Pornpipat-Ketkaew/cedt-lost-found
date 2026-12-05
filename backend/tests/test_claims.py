from conftest import image_bytes

MESSAGE = "It's mine. There is a photo of my cat inside."


def setup_claim(client, register, make_post):
    finder, owner = register("finder"), register("owner", discord="owner.discord")
    post = make_post(finder, secret_detail="photo of a cat")
    claim = client.post(f"/posts/{post['id']}/claims", json={"message": MESSAGE}, headers=owner)
    assert claim.status_code == 201, claim.text
    return finder, owner, post, claim.json()


def test_full_happy_path(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    stranger = register("stranger")
    other = client.post(f"/posts/{post['id']}/claims", json={"message": "Also mine, honestly!!"}, headers=stranger).json()

    # The finder sees both claims, with contact details to check the student.
    claims = client.get(f"/posts/{post['id']}/claims", headers=finder).json()
    assert [c["id"] for c in claims] == [claim["id"], other["id"]]
    assert claims[0]["claimer_contact"]["discord"] == "owner.discord"

    # Before approval the owner can't see the finder's contact.
    mine = client.get("/me/claims", headers=owner).json()[0]
    assert mine["status"] == "pending" and mine["poster_contact"] is None

    approved = client.post(f"/claims/{claim['id']}/approve", headers=finder)
    assert approved.status_code == 200 and approved.json()["status"] == "approved"

    # Approving closes the post and rejects the other claim, all at once.
    assert client.get(f"/posts/{post['id']}").json()["status"] == "returned"
    assert client.get("/me/claims", headers=stranger).json()[0]["status"] == "rejected"

    # Now the owner can see how to contact the finder.
    mine = client.get("/me/claims", headers=owner).json()[0]
    assert mine["status"] == "approved" and mine["poster_contact"]["name"] == "finder"


def test_claim_rules(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    assert client.post(f"/posts/{post['id']}/claims", json={"message": MESSAGE}, headers=finder).status_code == 400
    assert client.post(f"/posts/{post['id']}/claims", json={"message": MESSAGE}, headers=owner).status_code == 409
    assert client.post(f"/posts/{post['id']}/claims", json={"message": "short"}, headers=owner).status_code == 422
    assert client.post("/posts/999/claims", json={"message": MESSAGE}, headers=owner).status_code == 404


def test_only_the_poster_decides(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    stranger = register("stranger")
    assert client.post(f"/claims/{claim['id']}/approve", headers=owner).status_code == 403
    assert client.post(f"/claims/{claim['id']}/approve", headers=stranger).status_code == 403
    assert client.get(f"/posts/{post['id']}/claims", headers=stranger).status_code == 403


def test_reject_then_decided_claims_are_final(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    assert client.post(f"/claims/{claim['id']}/reject", headers=finder).json()["status"] == "rejected"
    assert client.post(f"/claims/{claim['id']}/approve", headers=finder).status_code == 409
    assert client.get(f"/posts/{post['id']}").json()["status"] == "open"


def test_no_claims_on_returned_posts(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    client.post(f"/claims/{claim['id']}/approve", headers=finder)
    late = client.post(f"/posts/{post['id']}/claims", json={"message": MESSAGE}, headers=register("late"))
    assert late.status_code == 409


def test_withdraw_claim(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    assert client.delete(f"/claims/{claim['id']}", headers=finder).status_code == 403
    assert client.delete(f"/claims/{claim['id']}", headers=owner).status_code == 204
    assert client.get("/me/claims", headers=owner).json() == []


def test_proof_photo_is_private(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    stranger = register("stranger")
    upload = client.post(
        f"/claims/{claim['id']}/photo", files={"photo": ("proof.jpg", image_bytes("JPEG"), "image/jpeg")}, headers=owner
    )
    assert upload.status_code == 200 and upload.json()["has_proof_photo"] is True

    url = f"/claims/{claim['id']}/photo"
    assert client.get(url, headers=owner).status_code == 200
    assert client.get(url, headers=finder).status_code == 200
    assert client.get(url, headers=stranger).status_code == 403
    assert client.get(url).status_code == 401


def test_claims_work_on_lost_posts_too(client, register, make_post):
    """On a LOST post the 'claim' means 'I found it'. The loser approves."""
    loser, helper = register("loser"), register("helper")
    post = make_post(loser, type="LOST", title="Grey umbrella")
    claim = client.post(f"/posts/{post['id']}/claims", json={"message": "I picked it up near the canteen."}, headers=helper).json()
    assert client.post(f"/claims/{claim['id']}/approve", headers=loser).status_code == 200
    assert client.get("/me/claims", headers=helper).json()[0]["poster_contact"]["name"] == "loser"


def test_my_posts_shows_claim_count(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    mine = client.get("/me/posts", headers=finder).json()
    assert mine[0]["claim_count"] == 1 and mine[0]["secret_detail"] == "photo of a cat"


def test_deleting_a_post_removes_its_claims(client, register, make_post):
    finder, owner, post, claim = setup_claim(client, register, make_post)
    assert client.delete(f"/posts/{post['id']}", headers=finder).status_code == 204
    assert client.get("/me/claims", headers=owner).json() == []
