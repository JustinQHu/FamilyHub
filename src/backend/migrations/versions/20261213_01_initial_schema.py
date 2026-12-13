"""Baseline schema for databases created before Alembic.

Revision ID: 20261213_01
"""
import sqlalchemy as sa
from alembic import op
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

revision = "20261213_01"
down_revision = None
branch_labels = None
depends_on = None


def baseline_metadata():
    metadata = sa.MetaData()
    sa.Table(
        "users", metadata,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True, index=True),
        sa.Column("password_hash", sa.String(255)),
        sa.Column("name", sa.String(100)),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "families", metadata,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "family_memberships", metadata,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id"), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("family_id", "user_id", name="unique_family_user"),
    )
    sa.Table(
        "family_invitations", metadata,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id"), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("invited_by_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("expires_at", sa.DateTime, nullable=False),
        sa.Column("accepted_at", sa.DateTime),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "family_sessions", metadata,
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("active_family_id", sa.String(36), sa.ForeignKey("families.id")),
        sa.Column("expires_at", sa.DateTime, nullable=False),
        sa.Column("is_revoked", sa.Boolean, nullable=False),
        sa.Column("token", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "email_tokens", metadata,
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id")),
        sa.Column("expires_at", sa.DateTime, nullable=False),
        sa.Column("is_used", sa.Boolean, nullable=False),
        sa.Column("token", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "email_codes", metadata,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, index=True),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime, nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False),
        sa.Column("is_used", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "family_planners", metadata,
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id"), primary_key=True),
        sa.Column("state_json", sa.Text, nullable=False),
        sa.Column("revision", sa.Integer, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "appliances", metadata,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("icon", sa.String(10), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("enabled_by_default", sa.Boolean, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "family_appliances", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id"), nullable=False),
        sa.Column("appliance_id", sa.String(36), sa.ForeignKey("appliances.id"), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("enabled_at", sa.DateTime, nullable=False),
        sa.UniqueConstraint("family_id", "appliance_id", name="unique_family_appliance"),
    )
    sa.Table(
        "planner_items", metadata,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("family_id", sa.String(36), sa.ForeignKey("families.id"), nullable=False),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column("category", sa.String(50)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("completion_count", sa.Integer, nullable=False),
        sa.Column("created_by_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("last_completed_at", sa.DateTime),
        sa.Column("last_completed_by_id", sa.String(36), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )
    sa.Table(
        "planner_item_completions", metadata,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("item_id", sa.String(36), sa.ForeignKey("planner_items.id"), nullable=False),
        sa.Column("completed_by_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("completed_at", sa.DateTime, nullable=False),
    )
    return metadata


def upgrade():
    connection = op.get_bind()
    metadata = baseline_metadata()
    inspector = sa.inspect(connection)
    existing_tables = set(inspector.get_table_names()) - {"alembic_version"}
    if not existing_tables:
        metadata.create_all(connection)
        return

    differences = compare_metadata(
        MigrationContext.configure(connection, opts={"compare_type": True, "compare_server_default": True}),
        metadata,
    )
    for table in metadata.sorted_tables:
        if table.name not in existing_tables:
            continue
        actual_pk = inspector.get_pk_constraint(table.name)["constrained_columns"]
        expected_pk = [column.name for column in table.primary_key.columns]
        if actual_pk != expected_pk:
            differences.append(f"Primary key differs for {table.name}")
        actual_unique = {
            tuple(constraint["column_names"])
            for constraint in inspector.get_unique_constraints(table.name)
        }
        expected_unique = {
            tuple(column.name for column in constraint.columns)
            for constraint in table.constraints
            if isinstance(constraint, sa.UniqueConstraint)
        }
        if actual_unique != expected_unique:
            differences.append(f"Unique constraints differ for {table.name}")
        if inspector.get_check_constraints(table.name):
            differences.append(f"Unexpected check constraints on {table.name}")
    if differences:
        raise RuntimeError(
            "Existing database does not match the initial migration; "
            f"back it up and reconcile its schema before deployment. Differences: {differences}"
        )


def downgrade():
    raise RuntimeError("The initial schema cannot be downgraded automatically.")
