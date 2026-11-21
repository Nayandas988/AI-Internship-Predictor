
"""create initial student and prediction schema

Revision ID: 6f2a9c1d8b40
Revises: None
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "6f2a9c1d8b40"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the original students and predictions tables."""

    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("graduation_year", sa.Integer(), nullable=False),
        sa.Column("department", sa.String(length=100), nullable=False),
        sa.Column("primary_target_roles", sa.String(length=255), nullable=False),
        sa.Column("cgpa", sa.Float(), nullable=False),
        sa.Column("tenth_percentage", sa.Float(), nullable=False),
        sa.Column("twelfth_percentage", sa.Float(), nullable=False),
        sa.Column("diploma_percentage", sa.Float(), nullable=False),
        sa.Column("has_diploma", sa.Integer(), nullable=False),
        sa.Column("active_backlogs", sa.String(length=50), nullable=False),
        sa.Column(
            "core_cs_fundamentals_knowledge",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "highest_contest_rating",
            sa.String(length=150),
            nullable=False,
        ),
        sa.Column("number_of_hackathons", sa.String(length=50), nullable=False),
        sa.Column("hackathon_wins", sa.String(length=50), nullable=False),
        sa.Column("github_activity", sa.String(length=255), nullable=False),
        sa.Column("completed_projects", sa.String(length=50), nullable=False),
        sa.Column("project_complexity", sa.String(length=500), nullable=False),
        sa.Column("certifications", sa.String(length=50), nullable=False),
        sa.Column("prior_internship", sa.String(length=150), nullable=False),
        sa.Column("mock_interviews", sa.String(length=50), nullable=False),
        sa.Column("english_communication", sa.Integer(), nullable=False),
        sa.Column("aptitude_preparedness", sa.Integer(), nullable=False),
        sa.Column(
            "position_of_responsibility",
            sa.String(length=150),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "cgpa >= 5.0 AND cgpa <= 10.0",
            name="ck_students_cgpa_range",
        ),
        sa.CheckConstraint(
            "tenth_percentage >= 40.0 AND tenth_percentage <= 100.0",
            name="ck_students_tenth_percentage_range",
        ),
        sa.CheckConstraint(
            "twelfth_percentage >= 34.79 AND twelfth_percentage <= 100.0",
            name="ck_students_twelfth_percentage_range",
        ),
        sa.CheckConstraint(
            "diploma_percentage >= 0.0 AND diploma_percentage <= 100.0",
            name="ck_students_diploma_percentage_range",
        ),
        sa.CheckConstraint(
            "has_diploma = ANY (ARRAY[0, 1])",
            name="ck_students_has_diploma",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_students_id",
        "students",
        ["id"],
        unique=False,
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("predicted_class", sa.Integer(), nullable=False),
        sa.Column("predicted_label", sa.String(length=100), nullable=False),
        sa.Column(
            "internship_success_probability",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "internship_failure_probability",
            sa.Float(),
            nullable=False,
        ),
        sa.Column("classification_threshold", sa.Float(), nullable=False),
        sa.Column("model_name", sa.String(length=150), nullable=False),
        sa.Column("model_version", sa.String(length=100), nullable=True),
        sa.Column(
            "explanation",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "predicted_class IN (0, 1)",
            name="ck_predictions_predicted_class",
        ),
        sa.CheckConstraint(
            "internship_success_probability >= 0.0 "
            "AND internship_success_probability <= 1.0",
            name="ck_predictions_success_probability",
        ),
        sa.CheckConstraint(
            "internship_failure_probability >= 0.0 "
            "AND internship_failure_probability <= 1.0",
            name="ck_predictions_failure_probability",
        ),
        sa.CheckConstraint(
            "classification_threshold >= 0.0 "
            "AND classification_threshold <= 1.0",
            name="ck_predictions_threshold",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["students.id"],
            name="predictions_student_id_fkey",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_predictions_id",
        "predictions",
        ["id"],
        unique=False,
    )

    op.create_index(
        "ix_predictions_student_id",
        "predictions",
        ["student_id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove the original predictions and students tables."""

    op.drop_index(
        "ix_predictions_student_id",
        table_name="predictions",
    )
    op.drop_index(
        "ix_predictions_id",
        table_name="predictions",
    )
    op.drop_table("predictions")

    op.drop_index(
        "ix_students_id",
        table_name="students",
    )
    op.drop_table("students")
