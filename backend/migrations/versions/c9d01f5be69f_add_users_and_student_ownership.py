
"""add users and student ownership

Revision ID: c9d01f5be69f
Revises:
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c9d01f5be69f"
# down_revision: Union[str, Sequence[str], None] = None
down_revision: Union[str, Sequence[str], None] = "6f2a9c1d8b40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(email) > 0",
            name="ck_users_email_not_empty",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )

    op.add_column(
        "students",
        sa.Column("user_id", sa.Integer(), nullable=True),
    )

    op.create_index(
        "ix_students_user_id",
        "students",
        ["user_id"],
        unique=True,
    )

    op.create_foreign_key(
        "fk_students_user_id_users",
        "students",
        "users",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint(
        "fk_students_user_id_users",
        "students",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_students_user_id",
        table_name="students",
    )

    op.drop_column("students", "user_id")

    op.drop_table("users")
