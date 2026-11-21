
"""strengthen database integrity constraints

Revision ID: e25ec14c1061
Revises: c9d01f5be69f
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e25ec14c1061"
down_revision: Union[str, Sequence[str], None] = "c9d01f5be69f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Remove redundant primary-key indexes.
    op.drop_index("ix_predictions_id", table_name="predictions")
    op.drop_index("ix_students_id", table_name="students")

    # Users.
    op.drop_constraint(
        "ck_users_email_not_empty",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_email_not_empty",
        "users",
        "length(trim(email)) > 0",
    )

    op.create_check_constraint(
        "ck_users_password_hash_not_empty",
        "users",
        "length(trim(hashed_password)) > 0",
    )

    op.alter_column(
        "users",
        "is_active",
        existing_type=sa.Boolean(),
        server_default=sa.text("true"),
        existing_nullable=False,
    )

    # Students: numeric and cross-field validation.
    student_checks = [
        (
            "ck_students_graduation_year_range",
            "graduation_year BETWEEN 2021 AND 2027",
        ),
        (
            "ck_students_core_cs_range",
            "core_cs_fundamentals_knowledge BETWEEN 2 AND 5",
        ),
        (
            "ck_students_english_range",
            "english_communication BETWEEN 1 AND 5",
        ),
        (
            "ck_students_aptitude_range",
            "aptitude_preparedness BETWEEN 1 AND 5",
        ),
        (
            "ck_students_diploma_consistency",
            "(has_diploma = 0 AND diploma_percentage = 0.0) OR "
            "(has_diploma = 1 AND diploma_percentage > 0.0)",
        ),
    ]

    for name, condition in student_checks:
        op.create_check_constraint(name, "students", condition)

    # Students: nonblank categorical fields.
    categorical_columns = [
        "department",
        "primary_target_roles",
        "active_backlogs",
        "highest_contest_rating",
        "number_of_hackathons",
        "hackathon_wins",
        "github_activity",
        "completed_projects",
        "project_complexity",
        "certifications",
        "prior_internship",
        "mock_interviews",
        "position_of_responsibility",
    ]

    constraint_names = [
        "ck_students_department_not_empty",
        "ck_students_target_roles_not_empty",
        "ck_students_backlogs_not_empty",
        "ck_students_contest_rating_not_empty",
        "ck_students_hackathons_not_empty",
        "ck_students_hackathon_wins_not_empty",
        "ck_students_github_activity_not_empty",
        "ck_students_projects_not_empty",
        "ck_students_project_complexity_not_empty",
        "ck_students_certifications_not_empty",
        "ck_students_prior_internship_not_empty",
        "ck_students_mock_interviews_not_empty",
        "ck_students_responsibility_not_empty",
    ]

    for column, name in zip(categorical_columns, constraint_names):
        op.create_check_constraint(
            name,
            "students",
            f"length(trim({column})) > 0",
        )

    # Predictions.
    prediction_checks = [
        (
            "ck_predictions_probability_sum",
            "ABS(internship_success_probability + "
            "internship_failure_probability - 1.0) <= 0.000001",
        ),
        (
            "ck_predictions_class_threshold_consistency",
            "(predicted_class = 1 AND "
            "internship_success_probability >= classification_threshold) "
            "OR "
            "(predicted_class = 0 AND "
            "internship_success_probability < classification_threshold)",
        ),
        (
            "ck_predictions_label_not_empty",
            "length(trim(predicted_label)) > 0",
        ),
        (
            "ck_predictions_model_name_not_empty",
            "length(trim(model_name)) > 0",
        ),
    ]

    for name, condition in prediction_checks:
        op.create_check_constraint(name, "predictions", condition)


def downgrade() -> None:
    # Predictions.
    op.drop_constraint(
        "ck_predictions_model_name_not_empty",
        "predictions",
        type_="check",
    )
    op.drop_constraint(
        "ck_predictions_label_not_empty",
        "predictions",
        type_="check",
    )
    op.drop_constraint(
        "ck_predictions_class_threshold_consistency",
        "predictions",
        type_="check",
    )
    op.drop_constraint(
        "ck_predictions_probability_sum",
        "predictions",
        type_="check",
    )

    # Students: categorical constraints.
    constraint_names = [
        "ck_students_department_not_empty",
        "ck_students_target_roles_not_empty",
        "ck_students_backlogs_not_empty",
        "ck_students_contest_rating_not_empty",
        "ck_students_hackathons_not_empty",
        "ck_students_hackathon_wins_not_empty",
        "ck_students_github_activity_not_empty",
        "ck_students_projects_not_empty",
        "ck_students_project_complexity_not_empty",
        "ck_students_certifications_not_empty",
        "ck_students_prior_internship_not_empty",
        "ck_students_mock_interviews_not_empty",
        "ck_students_responsibility_not_empty",
    ]

    for name in reversed(constraint_names):
        op.drop_constraint(name, "students", type_="check")

    # Students: numeric and cross-field constraints.
    student_names = [
        "ck_students_diploma_consistency",
        "ck_students_aptitude_range",
        "ck_students_english_range",
        "ck_students_core_cs_range",
        "ck_students_graduation_year_range",
    ]

    for name in student_names:
        op.drop_constraint(name, "students", type_="check")

    # Users.
    op.drop_constraint(
        "ck_users_password_hash_not_empty",
        "users",
        type_="check",
    )

    op.drop_constraint(
        "ck_users_email_not_empty",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_email_not_empty",
        "users",
        "length(email) > 0",
    )

    op.alter_column(
        "users",
        "is_active",
        existing_type=sa.Boolean(),
        server_default=None,
        existing_nullable=False,
    )

    # Restore the redundant indexes if the migration is downgraded.
    op.create_index(
        "ix_students_id",
        "students",
        ["id"],
        unique=False,
    )
    op.create_index(
        "ix_predictions_id",
        "predictions",
        ["id"],
        unique=False,
    )
