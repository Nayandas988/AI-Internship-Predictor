
"""add success probability constraint

Revision ID: b7e4c2a91f63
Revises: aabd39cdd7fd
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7e4c2a91f63"
down_revision: Union[str, Sequence[str], None] = "aabd39cdd7fd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add the missing success probability constraint if necessary."""

    bind = op.get_bind()
    inspector = sa.inspect(bind)

    existing_constraints = {
        constraint["name"]
        for constraint in inspector.get_check_constraints("predictions")
    }

    constraint_name = "ck_predictions_success_probability"

    if constraint_name not in existing_constraints:
        op.create_check_constraint(
            constraint_name,
            "predictions",
            "internship_success_probability >= 0.0 "
            "AND internship_success_probability <= 1.0",
        )


def downgrade() -> None:
    """Remove the success probability constraint."""

    bind = op.get_bind()
    inspector = sa.inspect(bind)

    existing_constraints = {
        constraint["name"]
        for constraint in inspector.get_check_constraints("predictions")
    }

    constraint_name = "ck_predictions_success_probability"

    if constraint_name in existing_constraints:
        op.drop_constraint(
            constraint_name,
            "predictions",
            type_="check",
        )
