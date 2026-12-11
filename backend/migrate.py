"""Bring the database schema up to date with Alembic.

Called when the server starts (main.py), or by hand:  python migrate.py

Databases made before migrations existed already have the tables (they were
made with create_all) but no "alembic_version" table. Running migration 0001
on them would fail ("table already exists"), so they are first "stamped":
marked as being at the revision that matches what they already have.
"""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from database import engine

HERE = Path(__file__).resolve().parent


def _config(connection) -> Config:
    cfg = Config(str(HERE / "alembic.ini"))
    cfg.set_main_option("script_location", str(HERE / "migrations"))
    cfg.attributes["connection"] = connection
    return cfg


def upgrade_database() -> None:
    with engine.begin() as connection:
        cfg = _config(connection)
        inspector = inspect(connection)
        tables = set(inspector.get_table_names())
        if "users" in tables and "alembic_version" not in tables:
            columns = {c["name"] for c in inspector.get_columns("users")}
            command.stamp(cfg, "head" if "email_verified" in columns else "0001")
        command.upgrade(cfg, "head")


if __name__ == "__main__":
    upgrade_database()
    print("Database is up to date.")
