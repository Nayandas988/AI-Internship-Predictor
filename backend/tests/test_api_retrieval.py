
import json
import sys
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from uuid import uuid4
from sqlalchemy import delete, select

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

# TARGET = "Internship_Success"

def test_database_backed_retrieval_apis():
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

    created_student_ids = []
    created_prediction_ids = []

    first_email = f"retrieval-a-{uuid4().hex}@example.com"
    second_email = f"retrieval-b-{uuid4().hex}@example.com"

    # Use the real database dependency, not the rollback test override.
    app.dependency_overrides.clear()

    try:
        # --------------------------------------------------
        # 1. Create a real student and prediction through the API
        # --------------------------------------------------
        with TestClient(app) as client:
            # Register the first test account.
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": first_email,
                    "password": "StrongPass123",
                },
            )
            assert response.status_code == 201, response.text

            # Log in as the first account.
            response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": first_email,
                    "password": "StrongPass123",
                },
            )
            assert response.status_code == 200, response.text

            first_token = response.json()["access_token"]

            client.headers.update(
                {"Authorization": f"Bearer {first_token}"}
            )

            # Register and authenticate a second account.
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": second_email,
                    "password": "StrongPass123",
                },
            )
            assert response.status_code == 201, response.text

            response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": second_email,
                    "password": "StrongPass123",
                },
            )
            assert response.status_code == 200, response.text

            second_token = response.json()["access_token"]

            response = client.post(
                "/api/v1/predict",
                json={
                    "student": student_data,
                    "include_explanation": True,
                },
            )

            assert response.status_code == 200, response.text

            original_result = response.json()

            student_id = original_result["student_id"]
            prediction_id = original_result["prediction_id"]

            created_student_ids.append(student_id)
            created_prediction_ids.append(prediction_id)

            # --------------------------------------------------
            # 2. Create a second prediction for the same student
            #    and another student with no prediction history
            # --------------------------------------------------
            with SessionLocal() as db:
                original_student = db.get(Student, student_id)
                original_prediction = db.get(
                    Prediction, prediction_id
                )

                assert original_student is not None
                assert original_prediction is not None

                # Clone the student profile without its ID.
                # student_values = {
                #     column.name: getattr(original_student, column.name)
                #     for column in Student.__table__.columns
                #     if column.name not in ("id", "created_at")
                # }

                # empty_history_student = Student(**student_values)

                # Get the second account's database ID.
                second_user = db.scalar(
                    select(User).where(User.email == second_email)
                )

                assert second_user is not None

                # Clone the profile but assign it to the second account.
                student_values = {
                    column.name: getattr(original_student, column.name)
                    for column in Student.__table__.columns
                    if column.name not in ("id", "user_id", "created_at")
                }

                empty_history_student = Student(
                    **student_values,
                    user_id=second_user.id,
                )

                db.add(empty_history_student)
                db.flush()

                empty_history_student_id = empty_history_student.id
                created_student_ids.append(empty_history_student_id)

                # Create a second prediction for the original student.
                second_prediction = Prediction(
                    student_id=student_id,
                    predicted_class=original_prediction.predicted_class,
                    predicted_label=original_prediction.predicted_label,
                    internship_success_probability=(
                        original_prediction.internship_success_probability
                    ),
                    internship_failure_probability=(
                        original_prediction.internship_failure_probability
                    ),
                    classification_threshold=(
                        original_prediction.classification_threshold
                    ),
                    model_name=original_prediction.model_name,
                    model_version=original_prediction.model_version,
                    explanation=original_prediction.explanation,
                    created_at=original_prediction.created_at,
                )

                db.add(second_prediction)
                db.flush()

                second_prediction_id = second_prediction.id
                created_prediction_ids.append(second_prediction_id)

                db.commit()

            # --------------------------------------------------
            # 3. Retrieve the student profile
            # --------------------------------------------------
            response = client.get(
                f"/api/v1/students/{student_id}"
            )

            assert response.status_code == 200, response.text

            profile = response.json()

            assert profile["id"] == student_id
            assert profile["cgpa"] == student_data["CGPA"]
            # assert profile["department"] == student_data["Department"]

            # Legacy profile fields are not submitted through the current API.
            assert profile["department"] is None
            assert profile["graduation_year"] is None
            assert profile["diploma_percentage"] is None
            assert profile["has_diploma"] is None

            assert "created_at" in profile

            # --------------------------------------------------
            # 4. Retrieve one prediction and its SHAP explanation
            # --------------------------------------------------
            response = client.get(
                f"/api/v1/predictions/{prediction_id}"
            )

            assert response.status_code == 200, response.text

            prediction = response.json()

            assert prediction["prediction_id"] == prediction_id
            assert prediction["student_id"] == student_id
            assert prediction["predicted_class"] in (0, 1)
            # assert prediction["model_name"] == "Logistic Regression"
            assert prediction["model_name"] == "LogisticRegression"

            # assert prediction["explanation"] is not None
            # assert (
            #     prediction["explanation"]["method"]
            #     == "SHAP LinearExplainer"
            # )

            assert prediction["explanation"] is not None

            assert (
                prediction["explanation"]["method"]
                == "Permutation SHAP"
            )

            assert (
                prediction["explanation"]["output_space"]
                == "probability"
            )

            assert (
                prediction["explanation"]["explained_output"]
                == "P(Internship_Success=1)"
            )

            assert len(
                prediction["explanation"]["all_feature_contributions"]
            ) == 18

            assert (
                prediction["explanation"]["reconstruction_error"] < 1e-5
            )

            # --------------------------------------------------
            # 5. Verify prediction history pagination
            # --------------------------------------------------

            # First page: retrieve one prediction.
            response = client.get(
                f"/api/v1/students/{student_id}/predictions",
                params={"skip": 0, "limit": 1},
            )

            assert response.status_code == 200, response.text

            first_page = response.json()

            assert first_page["student_id"] == student_id
            assert first_page["total_predictions"] == 2
            assert first_page["skip"] == 0
            assert first_page["limit"] == 1
            assert len(first_page["predictions"]) == 1

            # Second page: retrieve the remaining prediction.
            response = client.get(
                f"/api/v1/students/{student_id}/predictions",
                params={"skip": 1, "limit": 1},
            )

            assert response.status_code == 200, response.text

            second_page = response.json()

            assert second_page["total_predictions"] == 2
            assert second_page["skip"] == 1
            assert second_page["limit"] == 1
            assert len(second_page["predictions"]) == 1

            first_id = first_page["predictions"][0]["prediction_id"]
            second_id = second_page["predictions"][0]["prediction_id"]

            # Both pages must contain different records.
            assert first_id != second_id

            # Newest record must appear on the first page.
            assert first_id == second_prediction_id
            assert second_id == prediction_id

            # --------------------------------------------------
            # 5A. Verify pagination defaults
            # --------------------------------------------------
            response = client.get(
                f"/api/v1/students/{student_id}/predictions"
            )

            assert response.status_code == 200

            default_page = response.json()

            assert default_page["skip"] == 0
            assert default_page["limit"] == 10
            assert default_page["total_predictions"] == 2
            assert len(default_page["predictions"]) == 2

            # --------------------------------------------------
            # 5B. Verify invalid pagination parameters
            # --------------------------------------------------
            invalid_parameters = [
                {"skip": -1},
                {"limit": 0},
                {"limit": 101},
            ]

            for parameters in invalid_parameters:
                response = client.get(
                    f"/api/v1/students/{student_id}/predictions",
                    params=parameters,
                )

                assert response.status_code == 422

            # Switch to the second account, which owns the empty-history student.
            client.headers.update(
                {"Authorization": f"Bearer {second_token}"}
            )

            # --------------------------------------------------
            # 6. Verify empty prediction history
            # --------------------------------------------------
            response = client.get(
                f"/api/v1/students/{empty_history_student_id}/predictions"
            )

            assert response.status_code == 200, response.text

            empty_history = response.json()

            assert empty_history["student_id"] == empty_history_student_id
            assert empty_history["total_predictions"] == 0
            assert empty_history["predictions"] == []

            assert empty_history["skip"] == 0
            assert empty_history["limit"] == 10

            client.headers.update(
                {"Authorization": f"Bearer {first_token}"}
            )

            # --------------------------------------------------
            # 7. Verify nonexistent IDs return 404
            # --------------------------------------------------
            response = client.get("/api/v1/students/-1")
            assert response.status_code == 404

            response = client.get("/api/v1/predictions/-1")
            assert response.status_code == 404

            response = client.get(
                "/api/v1/students/-1/predictions"
            )
            assert response.status_code == 404

    finally:
        # --------------------------------------------------
        # 8. Clean up all records created by this test
        # --------------------------------------------------
        with SessionLocal() as cleanup_db:
            if created_prediction_ids:
                cleanup_db.execute(
                    delete(Prediction).where(
                        Prediction.id.in_(created_prediction_ids)
                    )
                )

            if created_student_ids:
                cleanup_db.execute(
                    delete(Student).where(
                        Student.id.in_(created_student_ids)
                    )
                )

            # Remove both temporary test accounts.
            cleanup_db.execute(
                delete(User).where(
                    User.email.in_([first_email, second_email])
                )
            )

            cleanup_db.commit()

        app.dependency_overrides.clear()
