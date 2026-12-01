import json
import sys
from pathlib import Path
from uuid import uuid4

import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import select

from ml.preprocessing import EXPECTED_FEATURES

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.connection import SessionLocal
from app.main import app
from app.models import Prediction, Student, User


DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

TARGET = "Internship_Success"


def test_prediction_is_persisted_in_postgresql():
    # 1. Prepare a valid student profile from the v9 dataset.
    df = pd.read_csv(DATA_PATH, keep_default_na=False)

    student_data = json.loads(
        df.loc[0, EXPECTED_FEATURES].to_json()
    )

    assert len(student_data) == 18
    assert list(student_data.keys()) == EXPECTED_FEATURES

    # student_data = json.loads(
    #     df.iloc[0].drop(labels=[TARGET]).to_json()
    # )

    # assert len(student_data) == 22

    student_id = None
    prediction_id = None

    # Use a unique email so repeated test runs do not conflict.
    test_email = f"db-test-{uuid4().hex}@example.com"

    # Ensure this test uses the real database dependency.
    app.dependency_overrides.clear()

    try:
        with TestClient(app) as client:

            # 2. Register a test user.
            register_response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": test_email,
                    "password": "StrongPass123",
                },
            )

            assert register_response.status_code == 201, (
                register_response.text
            )

            # 3. Log in and obtain an access token.
            login_response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": test_email,
                    "password": "StrongPass123",
                },
            )

            assert login_response.status_code == 200, (
                login_response.text
            )

            token = login_response.json()["access_token"]

            client.headers.update(
                {"Authorization": f"Bearer {token}"}
            )

            # 4. Send an authenticated prediction request.
            response = client.post(
                "/api/v1/predict",
                json={
                    "student": student_data,
                    "include_explanation": False,
                },
            )

        assert response.status_code == 200, response.text

        result = response.json()

        student_id = result["student_id"]
        prediction_id = result["prediction_id"]

        assert isinstance(student_id, int)
        assert isinstance(prediction_id, int)

        # 5. Open a separate database session and retrieve the records.
        with SessionLocal() as db:
            saved_student = db.get(Student, student_id)
            saved_prediction = db.get(Prediction, prediction_id)

            assert saved_student is not None
            assert saved_prediction is not None

            # Verify student profile fields were mapped correctly.

            # assert saved_student.graduation_year == student_data[
            #     "Graduation Year"
            # ]

            # Legacy fields are retained in the database but are not
            # submitted through the current 18-feature API.
            assert saved_student.graduation_year is None
            assert saved_student.department is None
            assert saved_student.diploma_percentage is None
            assert saved_student.has_diploma is None

            assert saved_student.cgpa == student_data["CGPA"]

            assert (
                saved_student.core_cs_fundamentals_knowledge
                == student_data[
                    "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)"
                ]
            )

            assert (
                saved_student.highest_contest_rating
                == student_data[
                    "Highest Contest Rating / Competitive Programming Level"
                ]
            )

            assert (
                saved_student.number_of_hackathons
                == student_data[
                    "Number of Hackathons or Coding Competitions Participated In"
                ]
            )

            # Verify the prediction record.
            assert saved_prediction.student_id == student_id

            assert (
                saved_prediction.predicted_class
                == result["predicted_class"]
            )

            assert (
                saved_prediction.predicted_label
                == result["predicted_label"]
            )

            assert (
                saved_prediction.internship_success_probability
                == result["internship_success_probability"]
            )

            assert (
                saved_prediction.internship_failure_probability
                == result["internship_failure_probability"]
            )

            assert saved_prediction.model_name == result["model_name"]
            assert saved_prediction.explanation is None

            # Verify the student-prediction relationship.
            assert saved_prediction.student.id == student_id

            # Verify the student belongs to the test account.
            assert saved_student.user.email == test_email

    finally:
        # 6. Delete test records, even if an assertion fails.
        with SessionLocal() as cleanup_db:

            if prediction_id is not None:
                prediction = cleanup_db.get(
                    Prediction, prediction_id
                )

                if prediction is not None:
                    cleanup_db.delete(prediction)

            if student_id is not None:
                student = cleanup_db.get(Student, student_id)

                if student is not None:
                    cleanup_db.delete(student)

            # Remove the temporary test account.
            test_user = cleanup_db.scalar(
                select(User).where(User.email == test_email)
            )

            if test_user is not None:
                cleanup_db.delete(test_user)

            cleanup_db.commit()

        app.dependency_overrides.clear()