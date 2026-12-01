
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from ml.prediction_service import validate_student_input

from app.core.dependencies import (
    get_current_user,
    get_owned_prediction,
    get_owned_student,
)
from app.database.connection import get_db
from app.models import Prediction, Student, User
from app.schemas.prediction import (
    PredictionHistoryResponse,
    PredictionRecordResponse,
    StudentProfile,
    StudentProfileResponse,
)

router = APIRouter()


# --------------------------------------------------
# SHARED HELPERS
# --------------------------------------------------


# Maps the 18 new API input fields to database columns.
PROFILE_FIELD_MAPPING = {
    "primary_target_roles": "primary_target_roles",
    "cgpa": "cgpa",
    "tenth_percentage": "tenth_percentage",
    "twelfth_percentage": "twelfth_percentage",
    "active_backlogs": "active_backlogs",
    "core_cs_fundamentals": "core_cs_fundamentals_knowledge",
    "contest_rating": "highest_contest_rating",
    "hackathons_participated": "number_of_hackathons",
    "hackathon_wins": "hackathon_wins",
    "github_activity": "github_activity",
    "completed_projects": "completed_projects",
    "project_complexity": "project_complexity",
    "certifications": "certifications",
    "prior_internship": "prior_internship",
    "mock_interviews": "mock_interviews",
    "english_communication": "english_communication",
    "aptitude_preparedness": "aptitude_preparedness",
    "position_of_responsibility": "position_of_responsibility",
}

# Includes all database fields for historical profile responses.
RESPONSE_FIELD_MAPPING = {
    "graduation_year": "graduation_year",
    "department": "department",
    **PROFILE_FIELD_MAPPING,
    "diploma_percentage": "diploma_percentage",
    "has_diploma": "has_diploma",
}



def serialize_student(student: Student) -> dict:
    """Convert a Student database record into the API response format."""

    return {
        "id": student.id,
        **{
            field: getattr(student, field)
            for field in RESPONSE_FIELD_MAPPING.values()
        },
        "created_at": student.created_at,
    }


def serialize_prediction(prediction: Prediction) -> dict:
    """Convert a Prediction database record into the API response format."""

    return {
        "prediction_id": prediction.id,
        "student_id": prediction.student_id,
        "predicted_class": prediction.predicted_class,
        "predicted_label": prediction.predicted_label,
        "internship_success_probability": (
            prediction.internship_success_probability
        ),
        "internship_failure_probability": (
            prediction.internship_failure_probability
        ),
        "classification_threshold": (
            prediction.classification_threshold
        ),
        "model_name": prediction.model_name,
        "model_version": prediction.model_version,
        "explanation": prediction.explanation,
        "submitted_profile": prediction.submitted_profile,
        "created_at": prediction.created_at,
    }


def validate_profile(profile: StudentProfile) -> dict:
    """Validate the profile using the same rules as the ML service."""

    student_data = profile.model_dump(by_alias=True)

    try:
        validate_student_input(student_data)
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return profile.model_dump()


def apply_profile(student: Student, profile_data: dict) -> None:
    """Map validated API fields to SQLAlchemy model attributes."""

    for api_field, db_field in PROFILE_FIELD_MAPPING.items():
        setattr(student, db_field, profile_data[api_field])


def get_history(
    student: Student,
    db: Session,
    skip: int,
    limit: int,
) -> dict:
    """Build paginated prediction history for a student."""

    count_statement = (
        select(func.count())
        .select_from(Prediction)
        .where(Prediction.student_id == student.id)
    )

    total_predictions = db.scalar(count_statement) or 0

    history_statement = (
        select(Prediction)
        .where(Prediction.student_id == student.id)
        .order_by(
            Prediction.created_at.desc(),
            Prediction.id.desc(),
        )
        .offset(skip)
        .limit(limit)
    )

    predictions = db.scalars(history_statement).all()

    return {
        "student_id": student.id,
        "predictions": [
            serialize_prediction(prediction)
            for prediction in predictions
        ],
        "skip": skip,
        "limit": limit,
        "total_predictions": total_predictions,
    }


# --------------------------------------------------
# CURRENT USER ENDPOINTS
# Keep these BEFORE /students/{student_id}.
# --------------------------------------------------

@router.get(
    "/students/me",
    response_model=StudentProfileResponse,
)
def get_my_student_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve the authenticated user's student profile."""

    statement = select(Student).where(
        Student.user_id == current_user.id
    )

    student = db.scalar(statement)

    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found. Complete your profile first.",
        )

    return serialize_student(student)


@router.put(
    "/students/me",
    response_model=StudentProfileResponse,
)
def create_or_update_my_student_profile(
    profile: StudentProfile,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create or update the authenticated user's student profile."""

    profile_data = validate_profile(profile)

    statement = select(Student).where(
        Student.user_id == current_user.id
    )

    student = db.scalar(statement)

    if student is None:
        student = Student(user_id=current_user.id)
        apply_profile(student, profile_data)
        db.add(student)
    else:
        apply_profile(student, profile_data)

    try:
        db.commit()
        db.refresh(student)

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A student profile already exists for this account.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database operation is currently unavailable.",
        ) from exc

    return serialize_student(student)


@router.get(
    "/students/me/predictions",
    response_model=PredictionHistoryResponse,
)
def get_my_prediction_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve the authenticated user's paginated prediction history."""

    statement = select(Student).where(
        Student.user_id == current_user.id
    )

    student = db.scalar(statement)

    if student is None:
        return {
            "student_id": None,
            "predictions": [],
            "skip": skip,
            "limit": limit,
            "total_predictions": 0,
        }

    return get_history(student, db, skip, limit)


# --------------------------------------------------
# EXISTING ID-BASED ENDPOINTS
# --------------------------------------------------

@router.get(
    "/students/{student_id}",
    response_model=StudentProfileResponse,
)
def get_student_profile(
    student: Student = Depends(get_owned_student),
):
    """Retrieve a student profile owned by the authenticated user."""

    return serialize_student(student)


@router.put(
    "/students/{student_id}",
    response_model=StudentProfileResponse,
)
def update_student_profile(
    profile: StudentProfile,
    student: Student = Depends(get_owned_student),
    db: Session = Depends(get_db),
):
    """Update an existing student profile without deleting its history."""

    profile_data = validate_profile(profile)
    apply_profile(student, profile_data)

    try:
        db.commit()
        db.refresh(student)

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database update is currently unavailable.",
        ) from exc

    return serialize_student(student)


@router.get(
    "/students/{student_id}/predictions",
    response_model=PredictionHistoryResponse,
)
def get_student_prediction_history(
    student: Student = Depends(get_owned_student),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Retrieve paginated prediction history for a student."""

    return get_history(student, db, skip, limit)


@router.get(
    "/predictions/{prediction_id}",
    response_model=PredictionRecordResponse,
)
def get_prediction(
    prediction: Prediction = Depends(get_owned_prediction),
):
    """Retrieve a prediction belonging to the authenticated user."""

    return serialize_prediction(prediction)


@router.delete(
    "/predictions/{prediction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_prediction(
    prediction: Prediction = Depends(get_owned_prediction),
    db: Session = Depends(get_db),
):
    """Delete a prediction owned by the authenticated user."""

    try:
        db.delete(prediction)
        db.commit()

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Prediction deletion is currently unavailable.",
        ) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)
