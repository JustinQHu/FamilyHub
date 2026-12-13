"""Add per-instance family app access."""
from alembic import op
import sqlalchemy as sa

revision = "20261213_04"
down_revision = "20261213_03"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "family_apps",
        sa.Column("all_members", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "family_app_access",
        sa.Column("app_id", sa.String(36), sa.ForeignKey("family_apps.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("membership_id", sa.String(36), sa.ForeignKey("family_memberships.id", ondelete="CASCADE"), primary_key=True),
    )


def downgrade():
    raise RuntimeError("App access settings cannot be safely discarded. Restore a backup instead.")
