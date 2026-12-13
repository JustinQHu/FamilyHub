"""Integration tests for schema creation and safe legacy adoption."""
import os
import importlib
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
baseline_metadata = importlib.import_module("migrations.versions.20261213_01_initial_schema").baseline_metadata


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
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261213_04"
        assert not compare_metadata(MigrationContext.configure(connection), Base.metadata)


def test_adopts_matching_database_without_losing_data(database):
    url, engine = database
    baseline_metadata().create_all(engine)
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO users (id, email, created_at) "
            "VALUES ('test-user', 'user@example.com', '2020-01-01')"
        ))
    assert_upgrade_succeeds(migrate(url))
    with engine.connect() as connection:
        assert connection.execute(text("SELECT email FROM users WHERE id='test-user'")).scalar_one() == "user@example.com"
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261213_04"


def test_existing_family_and_completions_are_migrated(database):
    url, engine = database
    assert_upgrade_succeeds(migrate(url, BACKEND / "alembic.ini", "20261213_01"))
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO users (id, email, created_at) VALUES ('u', 'u@example.com', '2020-01-01')"))
        connection.execute(text("INSERT INTO families (id, name, created_at) VALUES ('f', 'Family', '2020-01-01')"))
        connection.execute(text(
            "INSERT INTO planner_items (id, family_id, description, status, completion_count, created_by_id, created_at, updated_at) "
            "VALUES ('item', 'f', 'Dinner', 'completed', 1, 'u', '2020-01-01', '2020-01-01')"
        ))
        connection.execute(text(
            "INSERT INTO planner_item_completions (id, item_id, completed_by_id, completed_at) "
            "VALUES ('completion', 'item', 'u', '2020-01-01')"
        ))
    assert_upgrade_succeeds(migrate(url))
    with engine.connect() as connection:
        rows = connection.execute(text(
            "SELECT template, id, legacy_sound_settings FROM family_apps WHERE family_id = 'f' ORDER BY template"
        )).all()
        assert [row.template for row in rows] == ["activity-planner", "sound-space"]
        assert rows[1].legacy_sound_settings
        assert connection.execute(text("SELECT app_id FROM planner_items WHERE id='item'")).scalar_one() == rows[0].id
        assert connection.execute(text("SELECT item_id FROM planner_item_completions WHERE id='completion'")).scalar_one() == "item"


def test_existing_app_access_defaults_to_all(database):
    url, engine = database
    assert_upgrade_succeeds(migrate(url, BACKEND / "alembic.ini", "20261213_03"))
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO families (id, name, created_at) VALUES ('f', 'Family', '2020-01-01')"))
        connection.execute(text(
            "INSERT INTO family_apps (id, family_id, template, name, legacy_sound_settings, created_at) "
            "VALUES ('a', 'f', 'sound-space', 'Sound', false, '2020-01-01')"
        ))
    assert_upgrade_succeeds(migrate(url))
    with engine.connect() as connection:
        assert connection.execute(text("SELECT all_members FROM family_apps WHERE id='a'")).scalar_one()
        assert connection.execute(text("SELECT count(*) FROM family_app_access")).scalar_one() == 0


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
        baseline_metadata().create_all(engine)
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
        "down_revision = '20261213_04'\n"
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
