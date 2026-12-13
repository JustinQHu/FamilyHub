from alembic import context
from sqlalchemy import text

from app.database import Base, engine
from app import models  # Register models for autogeneration.


def run_migrations(connection):
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise RuntimeError("Offline migrations are not supported; schema validation requires a live database.")

with engine.connect() as connection:
    is_postgres = connection.dialect.name == "postgresql"
    if is_postgres:
        connection.execute(text("SELECT pg_advisory_lock(738238641)"))
        connection.commit()
    try:
        run_migrations(connection)
    finally:
        if connection.in_transaction():
            connection.rollback()
        if is_postgres:
            connection.execute(text("SELECT pg_advisory_unlock(738238641)"))
            connection.commit()
