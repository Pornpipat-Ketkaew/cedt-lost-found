"""Fill an empty database with demo users, posts and claims.

    python seed.py

Every demo account uses the password: password123
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from database import SessionLocal
from migrate import upgrade_database
from models import Claim, Post, User
from security import hash_password

NOW = datetime.now(timezone.utc)

USERS = [
    ("P'Ploy (TA)", "ploy.ta@chula.ac.th", None, "ploy.ta", "staff"),
    ("Moo", "moo@student.chula.ac.th", "6833000021", "moo.dev", "student"),
    ("Fah", "fah@student.chula.ac.th", "6833000039", None, "student"),
    ("Ton", "ton@student.chula.ac.th", "6833000047", "tonton", "student"),
]

# (author email, type, title, detail, category, place, pickup point, secret, hours ago)
POSTS = [
    ("ploy.ta@chula.ac.th", "FOUND", "Black leather wallet",
     "Left on a desk after the Comprog lab. Has a student card inside.",
     "wallet", "ENG4 room 301", "CEDT office, ENG4 3rd floor", "A sticker of a cat on the inside flap", 2),
    ("fah@student.chula.ac.th", "LOST", "White AirPods Pro case",
     "Lost it between the library and the canteen around noon. The case has a small scratch on the lid.",
     "electronics", "Engineering library, 2nd floor", None, None, 5),
    ("ploy.ta@chula.ac.th", "FOUND", "Casio fx-991 calculator",
     "Found after the Calculus midterm. Name written on the back has faded.",
     "stationery", "ENG3 lecture hall 1", "CEDT office, ENG4 3rd floor", "Initials written on the battery cover", 20),
    ("ton@student.chula.ac.th", "FOUND", "Blue Hydro Flask bottle",
     "Sitting on a bench outside the building after the Friday activity.",
     "bottle", "Front of ENG4", "Ask me on Discord", "Dent near the bottom and a Pokémon sticker", 26),
    ("moo@student.chula.ac.th", "LOST", "Grey Uniqlo hoodie",
     "Plain grey zip hoodie, size M. I think I left it on my chair in the morning class.",
     "clothing", "ENG4 room 404", None, None, 30),
    ("fah@student.chula.ac.th", "LOST", "Student ID card",
     "Lost my student card somewhere on the way to the faculty. Name: Fah.",
     "id-card", "Between Sala Phra Kiao and ENG4", None, None, 48),
    ("ploy.ta@chula.ac.th", "FOUND", "Set of keys with a Totoro keychain",
     "Three keys on a ring with a small Totoro keychain.",
     "keys", "ENG4 elevator lobby", "CEDT office, ENG4 3rd floor", "One of the keys is a small red padlock key", 72),
    ("ton@student.chula.ac.th", "FOUND", "Black JanSport backpack",
     "Empty backpack left in the classroom over the weekend. Already returned to its owner.",
     "bag", "ENG4 room 201", None, "Name tag on the strap", 120),
]


def main() -> None:
    upgrade_database()
    with SessionLocal() as db:
        if db.scalar(select(User).limit(1)):
            print("The database already has users. Nothing to do.")
            return

        users = {}
        for name, email, student_id, discord, role in USERS:
            user = User(name=name, email=email, student_id=student_id, discord=discord,
                        role=role, email_verified=True,  # demo accounts
                        password_hash=hash_password("password123"))
            db.add(user)
            users[email] = user
        db.flush()

        posts = []
        for email, kind, title, detail, category, place, pickup, secret, hours in POSTS:
            post = Post(author=users[email], type=kind, title=title, detail=detail, category=category,
                        place=place, pickup_point=pickup, secret_detail=secret,
                        created_at=NOW - timedelta(hours=hours))
            db.add(post)
            posts.append(post)
        db.flush()

        # A pending claim on the wallet, and a finished story on the backpack.
        db.add(Claim(post=posts[0], claimer=users["moo@student.chula.ac.th"],
                     message="I think it's mine! I lost my wallet after the Comprog lab. "
                             "There's a cat sticker inside.",
                     created_at=NOW - timedelta(hours=1)))
        backpack = posts[-1]
        backpack.status, backpack.returned_at = "returned", NOW - timedelta(hours=100)
        db.add(Claim(post=backpack, claimer=users["moo@student.chula.ac.th"],
                     message="That's my backpack, the name tag on the strap says Moo.",
                     status="approved", created_at=NOW - timedelta(hours=110),
                     decided_at=NOW - timedelta(hours=100)))
        db.commit()
        print(f"Added {len(USERS)} users and {len(POSTS)} posts. Password for all: password123")


if __name__ == "__main__":
    main()
