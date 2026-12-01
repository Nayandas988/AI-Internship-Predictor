
import json
from uuid import uuid4
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database.connection import SessionLocal
from app.main import app
from app.models import Student, User

from ml.preprocessing import EXPECTED_FEATURES


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

# TARGET = "Internship_Success"


def test_current_user_student_endpoints():
    """Test current-user profile and prediction-history endpoints."""

    df = pd.read_csv(DATA_PATH, keep_default_na=False)

    # student_data = json.loads(
    #     df.iloc[0].drop(labels=[TARGET]).to_json()
    # )

    student_data = json.loads(
    df.loc[0, EXPECTED_FEATURES].to_json()
    )

    assert len(student_data) == 18
    assert list(student_data.keys()) == EXPECTED_FEATURES

    first_email = f"current-user-a-{uuid4().hex}@example.com"
    second_email = f"current-user-b-{uuid4().hex}@example.com"

    created_user_emails = [first_email, second_email]
    created_student_ids = []

    app.dependency_overrides.clear()

    try:
        with TestClient(app) as client:

            # ------------------------------------------
            # 1. Register and authenticate first user
            # ------------------------------------------

            response = client.post(
                "/api/v1/auth/register",
                json={
                    "email": first_email,
                    "password": "StrongPass123",
                },
            )
            assert response.status_code == 201, response.text

            response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": first_email,
                    "password": "StrongPass123",
                },
            )
            assert response.status_code == 200, response.text

            first_token = response.json()["access_token"]

            client.headers.update({
                "Authorization": f"Bearer {first_token}"
            })

            # ------------------------------------------
            # 2. User without a profile
            # ------------------------------------------

            response = client.get("/api/v1/students/me")
            assert response.status_code == 404, response.text

            response = client.get(
                "/api/v1/students/me/predictions"
            )
            assert response.status_code == 200, response.text

            history = response.json()

            assert history["student_id"] is None
            assert history["predictions"] == []
            assert history["total_predictions"] == 0

            # ------------------------------------------
            # 3. Create the first user's profile
            # ------------------------------------------

            response = client.put(
                "/api/v1/students/me",
                json=student_data,
            )
            assert response.status_code == 200, response.text

            first_profile = response.json()
            first_student_id = first_profile["id"]

            created_student_ids.append(first_student_id)

            assert first_profile["id"] == first_student_id
            assert first_profile["cgpa"] == student_data["CGPA"]

            # ------------------------------------------
            # 4. Retrieve the first user's profile
            # ------------------------------------------

            response = client.get("/api/v1/students/me")
            assert response.status_code == 200, response.text

            assert response.json()["id"] == first_student_id

            # ------------------------------------------
            # 5. Update the first user's profile
            # ------------------------------------------

            updated_data = student_data.copy()

            original_cgpa = updated_data["CGPA"]
            updated_cgpa = (
                9.0 if original_cgpa != 9.0 else 8.9
            )

            updated_data["CGPA"] = updated_cgpa

            response = client.put(
                "/api/v1/students/me",
                json=updated_data,
            )
            assert response.status_code == 200, response.text

            updated_profile = response.json()

            assert updated_profile["id"] == first_student_id
            assert updated_profile["cgpa"] == updated_cgpa

            # Updating must not create a duplicate profile.
            response = client.get("/api/v1/students/me")
            assert response.status_code == 200

            assert response.json()["id"] == first_student_id


            # ------------------------------------------
            # Create a prediction for the first user
            # ------------------------------------------

            response = client.post(
                "/api/v1/predict",
                json={
                    "student": student_data,
                    "include_explanation": True,
                },
            )

            assert response.status_code == 200, response.text

            prediction_result = response.json()
            first_prediction_id = prediction_result["prediction_id"]

            assert prediction_result["student_id"] == first_student_id

            # Verify the prediction appears in current-user history.
            response = client.get(
                "/api/v1/students/me/predictions"
            )

            assert response.status_code == 200, response.text

            populated_history = response.json()

            assert populated_history["student_id"] == first_student_id
            assert populated_history["total_predictions"] == 1
            assert len(populated_history["predictions"]) == 1

            assert (
                populated_history["predictions"][0]["prediction_id"]
                == first_prediction_id
            )

            # Verify the owner can retrieve the prediction.
            response = client.get(
                f"/api/v1/predictions/{first_prediction_id}"
            )

            assert response.status_code == 200, response.text


            # ------------------------------------------
            # 6. Verify first user's populated history
            # ------------------------------------------

            response = client.get(
                "/api/v1/students/me/predictions"
            )

            assert response.status_code == 200, response.text

            history = response.json()

            assert history["student_id"] == first_student_id
            assert history["total_predictions"] == 1
            assert len(history["predictions"]) == 1

            assert (
                history["predictions"][0]["prediction_id"]
                == first_prediction_id
            )

            # ------------------------------------------
            # 7. Register and authenticate second user
            # ------------------------------------------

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

            client.headers.update({
                "Authorization": f"Bearer {second_token}"
            })

            # ------------------------------------------
            # 8. Second user initially has no profile
            # ------------------------------------------

            response = client.get("/api/v1/students/me")
            assert response.status_code == 404

            # ------------------------------------------
            # 9. Create second user's profile
            # ------------------------------------------

            response = client.put(
                "/api/v1/students/me",
                json=student_data,
            )
            assert response.status_code == 200, response.text

            second_student_id = response.json()["id"]
            created_student_ids.append(second_student_id)

            assert second_student_id != first_student_id


            # ------------------------------------------
            # Verify prediction ownership isolation
            # ------------------------------------------

            # Second user must not retrieve first user's prediction.
            response = client.get(
                f"/api/v1/predictions/{first_prediction_id}"
            )

            assert response.status_code == 404, response.text

            # Second user's history must not contain first user's prediction.
            response = client.get(
                "/api/v1/students/me/predictions"
            )

            assert response.status_code == 200, response.text

            second_user_history = response.json()

            assert second_user_history["student_id"] == second_student_id
            assert second_user_history["total_predictions"] == 0
            assert second_user_history["predictions"] == []


            # ------------------------------------------
            # 10. Verify current-user ownership isolation
            # ------------------------------------------

            response = client.get("/api/v1/students/me")
            assert response.status_code == 200

            assert response.json()["id"] == second_student_id

            # Switch back to the first user.
            client.headers.update({
                "Authorization": f"Bearer {first_token}"
            })

            response = client.get("/api/v1/students/me")
            assert response.status_code == 200

            assert response.json()["id"] == first_student_id
            assert response.json()["id"] != second_student_id

    finally:
        # ----------------------------------------------
        # 11. Clean up test records
        # ----------------------------------------------

        with SessionLocal() as cleanup_db:

            if created_student_ids:
                cleanup_db.execute(
                    delete(Student).where(
                        Student.id.in_(created_student_ids)
                    )
                )

            cleanup_db.execute(
                delete(User).where(
                    User.email.in_(created_user_emails)
                )
            )

            cleanup_db.commit()

        app.dependency_overrides.clear()
