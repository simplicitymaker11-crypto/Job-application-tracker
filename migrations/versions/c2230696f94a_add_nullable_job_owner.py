"""Add nullable job owner

Revision ID: c2230696f94a
Revises: 
Create Date: 2026-11-28 18:22:30.536506

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c2230696f94a'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    # unique=True and index=True on email create a unique index.
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # Keep this nullable so the existing job row can remain in the table.
    with op.batch_alter_table("job", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("owner_id", sa.Integer(), nullable=True)
        )
        batch_op.create_index("ix_job_owner_id", ["owner_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_job_owner_id_users",
            "users",
            ["owner_id"],
            ["id"],
        )


def downgrade():
    with op.batch_alter_table("job", schema=None) as batch_op:
        batch_op.drop_constraint(
            "fk_job_owner_id_users",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_job_owner_id")
        batch_op.drop_column("owner_id")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")