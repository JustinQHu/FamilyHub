"""Add family settings, user preferences, audit events and notifications."""
from alembic import op
import sqlalchemy as sa

revision = "20261213_05"
down_revision = "20261213_04"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "family_settings",
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id"), primary_key=True),
        sa.Column("timezone", sa.String(100), nullable=False),
    )
    op.create_table(
        "user_preferences",
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("locale", sa.String(10)),
        sa.Column("theme", sa.String(10)),
        sa.Column("family_notifications", sa.Boolean(), nullable=False),
        sa.Column("planner_notifications", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "family_audit_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id"), nullable=False),
        sa.Column("actor_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("app_id", sa.String(36), sa.ForeignKey("family_apps.id"), nullable=True),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("resource_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_family_audit_logs_family_id", "family_audit_logs", ["family_id"])
    op.create_table(
        "notifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("event_id", sa.String(36), sa.ForeignKey("family_audit_logs.id"), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("read_at", sa.DateTime()),
        sa.UniqueConstraint("event_id", "user_id", name="unique_notification_event_user"),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])


def downgrade():
    raise RuntimeError("Settings and audit history cannot be safely discarded. Restore a backup instead.")
