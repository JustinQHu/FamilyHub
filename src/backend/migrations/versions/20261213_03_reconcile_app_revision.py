"""Reconcile databases stamped with an earlier, replaced revision 02."""
import importlib

from alembic import op
import sqlalchemy as sa

revision = "20261213_03"
down_revision = "20261213_02"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    has_apps = inspector.has_table("family_apps")
    columns = {column["name"] for column in inspector.get_columns("planner_items")}

    if has_apps and "app_id" in columns and "deleted_at" not in columns:
        return
    if has_apps or "app_id" in columns or "deleted_at" not in columns:
        raise RuntimeError("Unexpected revision 02 schema; back up and reconcile the database manually.")

    deleted = connection.execute(
        sa.text("SELECT COUNT(*) FROM planner_items WHERE deleted_at IS NOT NULL")
    ).scalar_one()
    if deleted:
        raise RuntimeError(
            "The previous revision contains soft-deleted activities. "
            "Back up the database and decide how to retain them before migrating."
        )

    with op.batch_alter_table("planner_items") as batch:
        batch.drop_column("deleted_at")

    importlib.import_module("migrations.versions.20261213_02_family_apps").upgrade()


def downgrade():
    raise RuntimeError("This corrective migration cannot be downgraded automatically.")
