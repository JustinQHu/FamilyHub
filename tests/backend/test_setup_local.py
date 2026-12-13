"""Exercise local setup against isolated SQLite databases."""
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


@pytest.fixture
def local_setup(tmp_path):
    backend = tmp_path / "backend"
    backend.mkdir()
    for name in ("app", "migrations"):
        shutil.copytree(BACKEND / name, backend / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("alembic.ini", "setup-local.sh", ".env.example"):
        shutil.copy(BACKEND / name, backend / name)

    bin_dir = backend / "venv" / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "python").symlink_to(sys.executable)
    (bin_dir / "activate").write_text('export PATH="$PWD/venv/bin:$PATH"\n')
    pip = bin_dir / "pip"
    pip.write_text("#!/bin/sh\nexit 0\n")
    pip.chmod(0o755)

    url = f"sqlite:///{backend / 'familyhub.db'}"
    env = os.environ.copy()
    env.update(DATABASE_URL=url, DEBUG="false")
    return backend, url, env


def run_setup(local_setup):
    backend, _, env = local_setup
    return subprocess.run(
        ["bash", str(backend / "setup-local.sh")],
        cwd=backend.parent, env=env, capture_output=True, text=True,
    )


def assert_success(result):
    assert result.returncode == 0, result.stdout + result.stderr


def create_replaced_revision(local_setup, deleted=False):
    backend, url, env = local_setup
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(backend / "alembic.ini"), "upgrade", "20261213_01"],
        cwd=backend, env=env, capture_output=True, text=True,
    )
    assert_success(result)
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE planner_items ADD COLUMN deleted_at DATETIME"))
        connection.execute(text("UPDATE alembic_version SET version_num = '20261213_02'"))
        connection.execute(text("INSERT INTO users (id, email, created_at) VALUES ('u', 'u@example.com', '2020-01-01')"))
        connection.execute(text("INSERT INTO families (id, name, created_at) VALUES ('f', 'Family', '2020-01-01')"))
        connection.execute(text(
            "INSERT INTO planner_items (id, family_id, description, status, completion_count, created_by_id, "
            "created_at, updated_at, deleted_at) VALUES ('i', 'f', 'Dinner', 'completed', 1, 'u', "
            "'2020-01-01', '2020-01-01', :deleted_at)"
        ), {"deleted_at": "2021-01-01" if deleted else None})
        connection.execute(text(
            "INSERT INTO planner_item_completions (id, item_id, completed_by_id, completed_at) "
            "VALUES ('c', 'i', 'u', '2020-01-01')"
        ))
    engine.dispose()


def test_setup_from_another_directory_and_repeat(local_setup):
    backend, url, _ = local_setup
    assert_success(run_setup(local_setup))
    assert_success(run_setup(local_setup))
    assert (backend / ".env").exists()
    assert not (backend.parent / ".env").exists()
    engine = create_engine(url)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261213_04"
        assert not compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()


def test_setup_repairs_reused_revision_without_losing_data(local_setup):
    _, url, _ = local_setup
    create_replaced_revision(local_setup)
    assert_success(run_setup(local_setup))
    engine = create_engine(url)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT COUNT(*) FROM family_apps WHERE family_id = 'f'")).scalar_one() == 2
        assert connection.execute(text("SELECT description FROM planner_items WHERE id = 'i'")).scalar_one() == "Dinner"
        assert connection.execute(text("SELECT item_id FROM planner_item_completions WHERE id = 'c'")).scalar_one() == "i"
        assert not compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()


def test_setup_refuses_to_discard_soft_deleted_activities(local_setup):
    _, url, _ = local_setup
    create_replaced_revision(local_setup, deleted=True)
    result = run_setup(local_setup)
    assert result.returncode != 0
    assert "contains soft-deleted activities" in result.stderr
    engine = create_engine(url)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT deleted_at FROM planner_items WHERE id = 'i'")).scalar_one() is not None
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261213_02"
    engine.dispose()


def test_setup_rejects_schema_drift(local_setup):
    _, url, _ = local_setup
    assert_success(run_setup(local_setup))
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE users ADD COLUMN unexpected TEXT"))
    result = run_setup(local_setup)
    assert result.returncode != 0
    assert "New upgrade operations detected" in result.stdout + result.stderr
    engine.dispose()


def test_setup_rejects_in_memory_database(local_setup):
    local_setup[2]["DATABASE_URL"] = "sqlite:///:memory:"
    result = run_setup(local_setup)
    assert result.returncode != 0
    assert "requires a file-based SQLite" in result.stderr
