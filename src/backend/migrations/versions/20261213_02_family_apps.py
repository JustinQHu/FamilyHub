"""Introduce family app instances and assign existing planner items."""
from datetime import datetime
import uuid

from alembic import op
import sqlalchemy as sa

revision = "20261213_02"
down_revision = "20261213_01"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "family_apps",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id"), nullable=False),
        sa.Column("template", sa.String(30), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("legacy_sound_settings", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_family_apps_family_id", "family_apps", ["family_id"])
    with op.batch_alter_table("planner_items") as batch:
        batch.add_column(sa.Column("app_id", sa.String(36), nullable=True))
        batch.create_foreign_key("fk_planner_items_app_id", "family_apps", ["app_id"], ["id"])
        batch.create_index("ix_planner_items_app_id", ["app_id"])

    connection = op.get_bind()
    families = connection.execute(sa.text("SELECT id FROM families")).scalars().all()
    for family_id in families:
        planner_id = str(uuid.uuid4())
        now = datetime.utcnow()
        connection.execute(
            sa.text("INSERT INTO family_apps (id, family_id, template, name, legacy_sound_settings, created_at) "
                    "VALUES (:id, :family_id, :template, :name, :legacy, :created_at)"),
            [
                {"id": planner_id, "family_id": family_id, "template": "activity-planner",
                 "name": "Activity Planner", "legacy": False, "created_at": now},
                {"id": str(uuid.uuid4()), "family_id": family_id, "template": "sound-space",
                 "name": "Sound Space", "legacy": True, "created_at": now},
            ],
        )
        connection.execute(
            sa.text("UPDATE planner_items SET app_id = :app_id WHERE family_id = :family_id"),
            {"app_id": planner_id, "family_id": family_id},
        )
    with op.batch_alter_table("planner_items") as batch:
        batch.alter_column("app_id", existing_type=sa.String(36), nullable=False)


def downgrade():
    raise RuntimeError("App instances cannot be safely merged automatically. Restore a backup instead.")
