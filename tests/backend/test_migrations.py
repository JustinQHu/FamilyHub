"""Integration tests for schema creation and safe legacy adoption."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, text

from app.models import Base


BACKEND = Path(__file__).resolve().parents[2] / "src" / "backend"


def migrate(database_url, config=BACKEND / "alembic.ini", *args):
    env = os.environ.copy()
    env.update(DATABASE_URL=database_url, DEBUG="false")
    return subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(config), "upgrade", *(args or ("head",))],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.fixture
def database(tmp_path):
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    engine = create_engine(url)
    yield url, engine
    engine.dispose()


def assert_upgrade_succeeds(result):
    assert result.returncode == 0, result.stdout + result.stderr


def test_fresh_database_and_repeated_upgrade(database):
    url, engine = database
    assert_upgrade_succeeds(migrate(url))
    assert_upgrade_succeeds(migrate(url))
    with engine.connect() as connection:
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261213_01"
        assert not compare_metadata(MigrationContext.configure(connection), Base.metadata)


def test_adopts_matching_database_without_losing_data(database):
    url, engine = database
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO users (id, email, created_at) "
            "VALUES ('test-user', 'user@example.com', '2020-01-01')"
        ))
    assert_upgrade_succeeds(migrate(url))
    with engine.connect() as connection:
        assert connection.execute(text("SELECT email FROM users WHERE id='test-user'")).scalar_one() == "user@example.com"
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261213_01"


@pytest.mark.parametrize("drift", ["partial", "missing_column", "missing_index", "missing_pk", "extra_check"])
def test_rejects_incompatible_database_without_losing_data(database, drift):
    url, engine = database
    if drift == "partial":
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)"))
            connection.execute(text("INSERT INTO users (id) VALUES ('test-user')"))
    else:
        if drift in {"missing_pk", "extra_check"}:
            with engine.begin() as connection:
                id_column = "id VARCHAR(36) NOT NULL" if drift == "missing_pk" else "id VARCHAR(36) PRIMARY KEY NOT NULL"
                email_column = "email VARCHAR(255) NOT NULL CHECK (email <> '')" if drift == "extra_check" else "email VARCHAR(255) NOT NULL"
                connection.execute(text(
                    f"CREATE TABLE users ({id_column}, {email_column}, "
                    "password_hash VARCHAR(255), name VARCHAR(100), created_at DATETIME NOT NULL)"
                ))
                connection.execute(text("CREATE UNIQUE INDEX ix_users_email ON users (email)"))
        Base.metadata.create_all(engine)
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO users (id, email, created_at) "
                "VALUES ('test-user', 'user@example.com', '2020-01-01')"
            ))
            if drift == "missing_column":
                connection.execute(text("ALTER TABLE users DROP COLUMN name"))
            elif drift == "missing_index":
                connection.execute(text("DROP INDEX ix_users_email"))
    result = migrate(url)
    assert result.returncode != 0
    assert "Existing database does not match" in result.stderr
    with engine.connect() as connection:
        assert connection.execute(text("SELECT id FROM users")).scalar_one() == "test-user"
        assert connection.execute(text("SELECT count(*) FROM alembic_version")).scalar_one() == 0


def test_applies_later_revision_to_existing_database(database, tmp_path):
    url, engine = database
    assert_upgrade_succeeds(migrate(url))
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO users (id, email, created_at) "
            "VALUES ('test-user', 'user@example.com', '2020-01-01')"
        ))
    shutil.copytree(BACKEND / "migrations", tmp_path / "migrations")
    shutil.copy(BACKEND / "alembic.ini", tmp_path / "alembic.ini")
    (tmp_path / "migrations" / "versions" / "later.py").write_text(
        "from alembic import op\n"
        "import sqlalchemy as sa\n"
        "revision = 'later'\n"
        "down_revision = '20261213_01'\n"
        "branch_labels = None\n"
        "depends_on = None\n"
        "def upgrade():\n"
        "    op.add_column('users', sa.Column('nickname', sa.String(100)))\n"
        "def downgrade():\n"
        "    op.drop_column('users', 'nickname')\n"
    )
    assert_upgrade_succeeds(migrate(url, tmp_path / "alembic.ini"))
    with engine.connect() as connection:
        assert connection.execute(text("SELECT email, nickname FROM users")).one() == ("user@example.com", None)
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "later"
