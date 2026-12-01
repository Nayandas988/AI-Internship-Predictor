import json
import sys
from pathlib import Path
from uuid import uuid4
from sqlalchemy import select

import pandas as pd
from fastapi.testclient import TestClient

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


def test_student_profile_update_preserves_prediction_history():
    # Prepare a valid profile from the v9 dataset.
    df = pd.read_csv(DATA_PATH, keep_default_na=False)

    # student_data = json.loads(
    #     df.iloc[0].drop(labels=[TARGET]).to_json()
    # )

    student_data = json.loads(
    df.loc[0, EXPECTED_FEATURES].to_json()
    )

    assert len(student_data) == 18
    assert list(student_data.keys()) == EXPECTED_FEATURES

    student_id = None
    prediction_id = None
    test_email = f"profile-test-{uuid4().hex}@example.com"

    app.dependency_overrides.clear()

    try:
        with TestClient(app) as client:

            # 1. Register and authenticate a test user.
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

            # 2. Create a student and an initial prediction.
            response = client.post(
                "/api/v1/predict",
                json={
                    "student": student_data,
                    "include_explanation": False,
                },
            )

            assert response.status_code == 200, response.text

            initial_result = response.json()

            student_id = initial_result["student_id"]
            prediction_id = initial_result["prediction_id"]

            original_prediction = {
                "predicted_class": initial_result["predicted_class"],
                "predicted_label": initial_result["predicted_label"],
                "internship_success_probability": (
                    initial_result["internship_success_probability"]
                ),
                "internship_failure_probability": (
                    initial_result["internship_failure_probability"]
                ),
                "model_name": initial_result["model_name"],
            }

            # 3. Update the student's CGPA.
            updated_profile = student_data.copy()

            old_cgpa = float(updated_profile["CGPA"])
            new_cgpa = 10.0 if old_cgpa < 10.0 else 9.5

            updated_profile["CGPA"] = new_cgpa

            response = client.put(
                f"/api/v1/students/{student_id}",
                json=updated_profile,
            )

            assert response.status_code == 200, response.text

            updated_result = response.json()

            assert updated_result["id"] == student_id
            assert updated_result["cgpa"] == new_cgpa

            # 4. Verify the updated profile was saved in PostgreSQL.
            with SessionLocal() as db:
                saved_student = db.get(Student, student_id)

                assert saved_student is not None
                # assert saved_student.cgpa == new_cgpa
                # assert saved_student.user.email == test_email

                assert saved_student.cgpa == new_cgpa
                assert saved_student.user.email == test_email

                # Legacy fields are not submitted through the current API.
                assert saved_student.graduation_year is None
                assert saved_student.department is None
                assert saved_student.diploma_percentage is None
                assert saved_student.has_diploma is None

            # 5. Verify the old prediction was not modified.
            response = client.get(
                f"/api/v1/predictions/{prediction_id}"
            )

            assert response.status_code == 200, response.text

            saved_prediction = response.json()

            assert saved_prediction["student_id"] == student_id

            for field, original_value in original_prediction.items():
                assert saved_prediction[field] == original_value

            # 6. Verify removed legacy fields are rejected.
            invalid_profile = updated_profile.copy()

            invalid_profile["Has Diploma"] = 0
            invalid_profile["Diploma Percentage"] = 10.0

            response = client.put(
                f"/api/v1/students/{student_id}",
                json=invalid_profile,
            )

            assert response.status_code == 422

            # Rejected update must not modify the saved profile.
            with SessionLocal() as db:
                saved_student = db.get(Student, student_id)

                assert saved_student.cgpa == new_cgpa
                assert saved_student.graduation_year is None
                assert saved_student.department is None
                assert saved_student.diploma_percentage is None
                assert saved_student.has_diploma is None

            # 7. Verify updating a nonexistent student returns 404.
            response = client.put(
                "/api/v1/students/-1",
                json=updated_profile,
            )

            assert response.status_code == 404

    finally:
        # 8. Remove the records created by this test.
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

            test_user = cleanup_db.scalar(
                select(User).where(User.email == test_email)
            )

            if test_user is not None:
                cleanup_db.delete(test_user)

            cleanup_db.commit()

        app.dependency_overrides.clear()