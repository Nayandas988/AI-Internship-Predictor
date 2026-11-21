
import pytest

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.models import Student, Prediction


@pytest.fixture
def db_session():
    """Provide an isolated transaction for each database test."""
    connection = engine.connect()
    outer_transaction = connection.begin()

    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


def create_test_student():
    """Return a valid student profile matching the database schema."""
    return Student(
        graduation_year=2026,
        department="CSE",
        primary_target_roles="Software Development (SDE)",
        cgpa=8.2,
        tenth_percentage=85.0,
        twelfth_percentage=82.0,
        diploma_percentage=0.0,
        has_diploma=0,
        active_backlogs="0",
        core_cs_fundamentals_knowledge=4,
        highest_contest_rating="Beginner / Below 1400",
        number_of_hackathons="1",
        hackathon_wins="0",
        github_activity="3 = 2-4 clean project repositories",
        completed_projects="2",
        project_complexity=(
            "Level 3: Full-stack app or ML pipeline solving a "
            "custom problem (local execution)"
        ),
        certifications="1",
        prior_internship="None",
        mock_interviews="2",
        english_communication=4,
        aptitude_preparedness=3,
        position_of_responsibility="No",
    )


def create_test_prediction(
    student_id: int,
    probability: float = 0.72,
):
    """Return a valid prediction record."""
    return Prediction(
        student_id=student_id,
        predicted_class=1 if probability >= 0.5 else 0,
        predicted_label=(
            "Internship Success"
            if probability >= 0.5
            else "Currently Unsuccessful"
        ),
        internship_success_probability=probability,
        internship_failure_probability=1.0 - probability,
        classification_threshold=0.5,
        model_name="Logistic Regression",
        model_version="test-v1",
        explanation={
            "method": "SHAP LinearExplainer",
            "output_space": "log_odds",
            "base_value_log_odds": 0.18,
            "top_positive_contributions": [
                {
                    "feature": "CGPA",
                    "contribution": 0.15,
                }
            ],
            "interpretation_note": (
                "Test explanation only; not a real prediction."
            ),
        },
    )


def test_insert_and_retrieve_student(db_session):
    student = create_test_student()

    db_session.add(student)
    db_session.flush()

    student_id = student.id

    assert student_id is not None

    retrieved = db_session.execute(
        select(Student).where(Student.id == student_id)
    ).scalar_one()

    assert retrieved.department == "CSE"
    assert retrieved.cgpa == pytest.approx(8.2)
    assert retrieved.has_diploma == 0


def test_insert_and_retrieve_prediction(db_session):
    student = create_test_student()
    db_session.add(student)
    db_session.flush()

    prediction = create_test_prediction(student.id)

    db_session.add(prediction)
    db_session.flush()

    retrieved = db_session.execute(
        select(Prediction).where(
            Prediction.id == prediction.id
        )
    ).scalar_one()

    assert retrieved.student_id == student.id
    assert retrieved.predicted_class == 1
    assert retrieved.internship_success_probability == pytest.approx(0.72)
    assert retrieved.internship_failure_probability == pytest.approx(0.28)


def test_student_can_have_multiple_predictions(db_session):
    student = create_test_student()
    db_session.add(student)
    db_session.flush()

    first_prediction = create_test_prediction(
        student.id,
        probability=0.65,
    )

    second_prediction = create_test_prediction(
        student.id,
        probability=0.78,
    )

    db_session.add_all([
        first_prediction,
        second_prediction,
    ])

    db_session.flush()

    retrieved_student = db_session.execute(
        select(Student).where(Student.id == student.id)
    ).scalar_one()

    assert len(retrieved_student.predictions) == 2

    probabilities = sorted(
        prediction.internship_success_probability
        for prediction in retrieved_student.predictions
    )

    assert probabilities == pytest.approx([0.65, 0.78])


def test_shap_jsonb_persistence(db_session):
    student = create_test_student()
    db_session.add(student)
    db_session.flush()

    prediction = create_test_prediction(student.id)
    db_session.add(prediction)
    db_session.flush()

    retrieved = db_session.execute(
        select(Prediction).where(
            Prediction.id == prediction.id
        )
    ).scalar_one()

    explanation = retrieved.explanation

    assert explanation is not None
    assert explanation["method"] == "SHAP LinearExplainer"
    assert explanation["output_space"] == "log_odds"
    assert explanation["top_positive_contributions"][0]["feature"] == "CGPA"


def test_transaction_rollback(db_session):
    student = create_test_student()

    db_session.add(student)
    db_session.flush()

    student_id = student.id

    assert student_id is not None

    # Roll back the current transaction/savepoint.
    db_session.rollback()

    retrieved = db_session.execute(
        select(Student).where(Student.id == student_id)
    ).scalar_one_or_none()

    assert retrieved is None
