"""The migrations must build exactly the tables that models.py describes."""
import os
import tempfile
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

import migrate
from database import Base


@pytest.fixture
def fresh_engine(monkeypatch):
    """An empty database of the same kind as the test database."""
    url = os.environ["DATABASE_URL"]
    if url.startswith("sqlite"):
        engine = create_engine(f"sqlite:///{Path(tempfile.mkdtemp()) / 'm.db'}")
    else:  # PostgreSQL in CI: use a separate schema so the other tests are untouched
        engine = create_engine(url)
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA IF EXISTS migtest CASCADE"))
            conn.execute(text("CREATE SCHEMA migtest"))
        engine = create_engine(url, connect_args={"options": "-csearch_path=migtest"})
    monkeypatch.setattr(migrate, "engine", engine)
    yield engine
    engine.dispose()


def _differences(engine):
    with engine.connect() as conn:
        return compare_metadata(MigrationContext.configure(conn), Base.metadata)


def test_upgrade_on_empty_database_matches_models(fresh_engine):
    migrate.upgrade_database()
    assert _differences(fresh_engine) == []


def test_database_from_before_migrations_is_stamped_then_upgraded(fresh_engine):
    # Build the old schema (revision 0001) and forget that Alembic did it,
    # like the live database that create_all made on 8 Dec.
    with fresh_engine.begin() as conn:
        command.upgrade(migrate._config(conn), "0001")
        conn.execute(text("DROP TABLE alembic_version"))
        conn.execute(text("INSERT INTO users (name, email, password_hash, role) VALUES ('Old', 'old@x.th', 'h', 'student')"))

    migrate.upgrade_database()  # must not fail with "table already exists"

    assert _differences(fresh_engine) == []
    columns = {c["name"] for c in inspect(fresh_engine).get_columns("users")}
    assert "email_verified" in columns
    with fresh_engine.connect() as conn:
        assert conn.execute(text("SELECT email_verified FROM users")).scalar() in (False, 0)
