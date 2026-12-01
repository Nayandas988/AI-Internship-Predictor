
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.prediction import Prediction
    from app.models.user import User


class Student(Base):
    __tablename__ = "students"

    __table_args__ = (
        CheckConstraint(
            "cgpa >= 5.0 AND cgpa <= 10.0",
            name="ck_students_cgpa_range",
        ),
        CheckConstraint(
            "tenth_percentage >= 40.0 AND tenth_percentage <= 100.0",
            name="ck_students_tenth_percentage_range",
        ),
        CheckConstraint(
            "twelfth_percentage >= 34.79 AND twelfth_percentage <= 100.0",
            name="ck_students_twelfth_percentage_range",
        ),
        # CheckConstraint(
        #     "diploma_percentage >= 0.0 AND diploma_percentage <= 100.0",
        #     name="ck_students_diploma_percentage_range",
        # ),
        # CheckConstraint(
        #     "has_diploma IN (0, 1)",
        #     name="ck_students_has_diploma",
        # ),
        # CheckConstraint(
        #     "graduation_year BETWEEN 2021 AND 2027",
        #     name="ck_students_graduation_year_range",
        # ),
        CheckConstraint(
            "core_cs_fundamentals_knowledge BETWEEN 2 AND 5",
            name="ck_students_core_cs_range",
        ),
        CheckConstraint(
            "english_communication BETWEEN 1 AND 5",
            name="ck_students_english_range",
        ),
        CheckConstraint(
            "aptitude_preparedness BETWEEN 1 AND 5",
            name="ck_students_aptitude_range",
        ),
        # CheckConstraint(
        #     "(has_diploma = 0 AND diploma_percentage = 0.0) OR "
        #     "(has_diploma = 1 AND diploma_percentage > 0.0)",
        #     name="ck_students_diploma_consistency",
        # ),
        # CheckConstraint(
        #     "length(trim(department)) > 0",
        #     name="ck_students_department_not_empty",
        # ),
        CheckConstraint(
            "length(trim(primary_target_roles)) > 0",
            name="ck_students_target_roles_not_empty",
        ),
        CheckConstraint(
            "length(trim(active_backlogs)) > 0",
            name="ck_students_backlogs_not_empty",
        ),
        CheckConstraint(
            "length(trim(highest_contest_rating)) > 0",
            name="ck_students_contest_rating_not_empty",
        ),
        CheckConstraint(
            "length(trim(number_of_hackathons)) > 0",
            name="ck_students_hackathons_not_empty",
        ),
        CheckConstraint(
            "length(trim(hackathon_wins)) > 0",
            name="ck_students_hackathon_wins_not_empty",
        ),
        CheckConstraint(
            "length(trim(github_activity)) > 0",
            name="ck_students_github_activity_not_empty",
        ),
        CheckConstraint(
            "length(trim(completed_projects)) > 0",
            name="ck_students_projects_not_empty",
        ),
        CheckConstraint(
            "length(trim(project_complexity)) > 0",
            name="ck_students_project_complexity_not_empty",
        ),
        CheckConstraint(
            "length(trim(certifications)) > 0",
            name="ck_students_certifications_not_empty",
        ),
        CheckConstraint(
            "length(trim(prior_internship)) > 0",
            name="ck_students_prior_internship_not_empty",
        ),
        CheckConstraint(
            "length(trim(mock_interviews)) > 0",
            name="ck_students_mock_interviews_not_empty",
        ),
        CheckConstraint(
            "length(trim(position_of_responsibility)) > 0",
            name="ck_students_responsibility_not_empty",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        # index=True,
    )

    # Account ownership
    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
        index=True,
    )

    user: Mapped["User | None"] = relationship(
        "User",
        back_populates="student",
    )

    # Academic information

    graduation_year: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    department: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    primary_target_roles: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    cgpa: Mapped[float] = mapped_column(Float, nullable=False)
    tenth_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    twelfth_percentage: Mapped[float] = mapped_column(Float, nullable=False)

    diploma_percentage: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    has_diploma: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    # Technical skills
    active_backlogs: Mapped[str] = mapped_column(String(50), nullable=False)
    core_cs_fundamentals_knowledge: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    highest_contest_rating: Mapped[str] = mapped_column(
        String(150), nullable=False
    )
    number_of_hackathons: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    hackathon_wins: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    github_activity: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    completed_projects: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    project_complexity: Mapped[str] = mapped_column(
        String(500), nullable=False
    )
    certifications: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    # Experience and behavioral information
    prior_internship: Mapped[str] = mapped_column(
        String(150), nullable=False
    )
    mock_interviews: Mapped[str] = mapped_column(
        String(50), nullable=False
    )
    english_communication: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    aptitude_preparedness: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    position_of_responsibility: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # One profile can have multiple prediction records.
    predictions: Mapped[list["Prediction"]] = relationship(
        "Prediction",
        back_populates="student",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
