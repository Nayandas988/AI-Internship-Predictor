
from datetime import datetime
# from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.models.student import Student


class Prediction(Base):
    __tablename__ = "predictions"

    __table_args__ = (
        CheckConstraint(
            "predicted_class IN (0, 1)",
            name="ck_predictions_predicted_class",
        ),
        CheckConstraint(
            "internship_success_probability BETWEEN 0.0 AND 1.0",
            name="ck_predictions_success_probability",
        ),
        CheckConstraint(
            "internship_failure_probability BETWEEN 0.0 AND 1.0",
            name="ck_predictions_failure_probability",
        ),
        CheckConstraint(
            "classification_threshold BETWEEN 0.0 AND 1.0",
            name="ck_predictions_threshold",
        ),
        CheckConstraint(
            "ABS(internship_success_probability + "
            "internship_failure_probability - 1.0) <= 0.000001",
            name="ck_predictions_probability_sum",
        ),
        CheckConstraint(
            "(predicted_class = 1 AND "
            "internship_success_probability >= classification_threshold) "
            "OR "
            "(predicted_class = 0 AND "
            "internship_success_probability < classification_threshold)",
            name="ck_predictions_class_threshold_consistency",
        ),
        CheckConstraint(
            "length(trim(predicted_label)) > 0",
            name="ck_predictions_label_not_empty",
        ),
        CheckConstraint(
            "length(trim(model_name)) > 0",
            name="ck_predictions_model_name_not_empty",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        # index=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    predicted_class: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    predicted_label: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    internship_success_probability: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    internship_failure_probability: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    classification_threshold: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    model_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    # Populate this when explicit model artifact versioning is introduced.
    model_version: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    explanation: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    submitted_profile: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    student: Mapped["Student"] = relationship(
        "Student",
        back_populates="predictions",
    )
