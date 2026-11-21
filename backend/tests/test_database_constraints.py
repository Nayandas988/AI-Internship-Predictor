
import pytest
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.models.student import Student
from app.models.prediction import Prediction


def valid_student(**overrides):
    """Build a valid student record for database constraint tests."""

    data = {
        "graduation_year": 2027,
        "department": "Information Technology",
        "primary_target_roles": "Software Developer",
        "cgpa": 8.0,
        "tenth_percentage": 85.0,
        "twelfth_percentage": 80.0,
        "diploma_percentage": 0.0,
        "has_diploma": 0,
        "active_backlogs": "None",
        "core_cs_fundamentals_knowledge": 4,
        "highest_contest_rating": "Intermediate",
        "number_of_hackathons": "2",
        "hackathon_wins": "1",
        "github_activity": "Active",
        "completed_projects": "3",
        "project_complexity": "Intermediate",
        "certifications": "2",
        "prior_internship": "None",
        "mock_interviews": "3",
        "english_communication": 3,
        "aptitude_preparedness": 4,
        "position_of_responsibility": "Club Member",
    }

    data.update(overrides)
    return Student(**data)


def valid_prediction(student, **overrides):
    """Build a valid prediction record."""

    data = {
        "student_id": student.id,
        "predicted_class": 1,
        "predicted_label": "Predicted Internship Success",
        "internship_success_probability": 0.70,
        "internship_failure_probability": 0.30,
        "classification_threshold": 0.50,
        "model_name": "Logistic Regression",
        "model_version": None,
        "explanation": None,
    }

    data.update(overrides)
    return Prediction(**data)


# -------------------------
# User constraints
# -------------------------

@pytest.mark.parametrize(
    "email,password_hash",
    [
        ("   ", "valid_hash"),
        ("valid@example.com", "   "),
    ],
)
def test_invalid_user_data_rejected(
    db_session,
    email,
    password_hash,
):
    user = User(
        email=email,
        hashed_password=password_hash,
    )

    db_session.add(user)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_valid_user_insert_succeeds(db_session):
    user = User(
        email="valid@example.com",
        hashed_password="valid_argon2_hash",
    )

    db_session.add(user)
    db_session.flush()

    assert user.id is not None


# -------------------------
# Student constraints
# -------------------------

@pytest.mark.parametrize(
    "field,value",
    [
        ("graduation_year", 2028),
        ("core_cs_fundamentals_knowledge", 6),
        ("english_communication", 0),
        ("aptitude_preparedness", 6),
        ("has_diploma", 0),
        ("department", "   "),
    ],
)
def test_invalid_student_data_rejected(
    db_session,
    field,
    value,
):
    overrides = {field: value}

    if field == "has_diploma":
        overrides["diploma_percentage"] = 50.0

    student = valid_student(**overrides)

    db_session.add(student)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_valid_student_boundary_values_succeed(db_session):
    student = valid_student(
        graduation_year=2027,
        core_cs_fundamentals_knowledge=5,
        english_communication=1,
        aptitude_preparedness=5,
        has_diploma=1,
        diploma_percentage=0.01,
    )

    db_session.add(student)
    db_session.flush()

    assert student.id is not None


# -------------------------
# Prediction constraints
# -------------------------

@pytest.mark.parametrize(
    "overrides",
    [
        {
            "internship_success_probability": 0.60,
            "internship_failure_probability": 0.50,
        },
        {
            "predicted_class": 1,
            "internship_success_probability": 0.40,
            "internship_failure_probability": 0.60,
            "classification_threshold": 0.50,
        },
        {
            "predicted_label": "   ",
        },
        {
            "model_name": "   ",
        },
    ],
)
def test_invalid_prediction_data_rejected(
    db_session,
    overrides,
):
    student = valid_student()
    db_session.add(student)
    db_session.flush()

    prediction = valid_prediction(student, **overrides)
    db_session.add(prediction)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_prediction_equal_to_threshold_is_valid(db_session):
    student = valid_student()
    db_session.add(student)
    db_session.flush()

    prediction = valid_prediction(
        student,
        predicted_class=1,
        internship_success_probability=0.50,
        internship_failure_probability=0.50,
        classification_threshold=0.50,
    )

    db_session.add(prediction)
    db_session.flush()

    assert prediction.id is not None
