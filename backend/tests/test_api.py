
import json
from pathlib import Path

import pandas as pd
import pytest

# from fastapi.testclient import TestClient
# from app.main import app

from datetime import timedelta

import jwt

from app.core.config import get_settings
from app.core.security import create_access_token
from app.models import User
from app.main import app

from app.database.connection import get_db
from app.models import User
from sqlalchemy import select

import sys

from ml.preprocessing import EXPECTED_FEATURES

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

TARGET = "Internship_Success"

PREDICTION_URL = "/api/v1/predict"
STATUS_URL = "/api/v1/model/status"


# --------------------------------------------------
# TEST FIXTURES
# --------------------------------------------------


@pytest.fixture
def authenticated_client(client):
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "api-test@example.com",
            "password": "StrongPass123",
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "api-test@example.com",
            "password": "StrongPass123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    return client


# @pytest.fixture(scope="module")
# def valid_student():

#     df = pd.read_csv(
#         DATA_PATH,
#         keep_default_na=False
#     )

#     # Convert the first real dataset row into JSON-safe values.
#     student = json.loads(
#         df.iloc[0].drop(labels=[TARGET]).to_json()
#     )

#     assert len(student) == 22

#     return student


@pytest.fixture(scope="module")
def valid_student():

    df = pd.read_csv(
        DATA_PATH,
        keep_default_na=False,
    )

    # Select only the canonical 18 model features
    # in the exact order expected by the ML pipeline.
    student = json.loads(
        df.loc[0, EXPECTED_FEATURES].to_json()
    )

    assert len(student) == 18
    assert list(student.keys()) == EXPECTED_FEATURES

    return student


@pytest.fixture(scope="module")
def valid_prediction_request(valid_student):

    return {
        "student": valid_student,
        "include_explanation": False
    }


def assert_database_ids(data):
    assert isinstance(data["student_id"], int)
    assert data["student_id"] > 0

    assert isinstance(data["prediction_id"], int)
    assert data["prediction_id"] > 0


# --------------------------------------------------
# TEST 1: HEALTH ENDPOINT
# --------------------------------------------------

def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert (
        data["application"]
        == "AI-Based Internship Success Predictor"
    )


# --------------------------------------------------
# TEST 2: MODEL STATUS ENDPOINT
# --------------------------------------------------

def test_model_status_endpoint(client):

    response = client.get(STATUS_URL)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ready"
    assert data["model_loaded"] is True
    assert data["model_name"] == "LogisticRegression"
    assert data["feature_count"] == 18
    assert data["numeric_feature_count"] == 6
    assert data["categorical_feature_count"] == 12
    assert data["threshold"] == 0.50

    # SHAP initialization may depend on earlier test execution.
    assert isinstance(data["shap_initialized"], bool)


# --------------------------------------------------
# TEST 3: PREDICTION WITHOUT SHAP
# --------------------------------------------------

def test_prediction_without_explanation(
    authenticated_client,
    valid_prediction_request
):

    response = authenticated_client.post(
        PREDICTION_URL,
        json=valid_prediction_request
    )

    assert response.status_code == 200

    data = response.json()
    assert_database_ids(data)

    assert data["predicted_class"] in (0, 1)

    assert 0 <= data["internship_success_probability"] <= 1
    assert 0 <= data["internship_failure_probability"] <= 1

    assert abs(
        data["internship_success_probability"]
        + data["internship_failure_probability"]
        - 1.0
    ) < 1e-7

    # assert data["model_name"] == "Logistic Regression"
    assert data["model_name"] == "LogisticRegression"
    assert data["explanation"] is None


# --------------------------------------------------
# TEST 4: PREDICTION WITH SHAP
# --------------------------------------------------

def test_prediction_with_shap(
    authenticated_client,
    valid_student
):

    request_body = {
        "student": valid_student,
        "include_explanation": True
    }

    response = authenticated_client.post(
        PREDICTION_URL,
        json=request_body
    )

    assert response.status_code == 200

    data = response.json()
    assert_database_ids(data)

    explanation = data["explanation"]

    assert explanation is not None

    assert explanation["method"] == "Permutation SHAP"
    assert explanation["output_space"] == "probability"
    assert explanation["explained_output"] == "P(Internship_Success=1)"

    assert len(
        explanation["all_feature_contributions"]
    ) == 18

    assert explanation["reconstruction_error"] < 1e-5

    assert len(
        explanation["top_positive_contributions"]
    ) <= 5

    assert len(
        explanation["top_negative_contributions"]
    ) <= 5


# --------------------------------------------------
# TEST 5: MISSING STUDENT FIELD
# --------------------------------------------------

def test_missing_student_field_rejected(
    authenticated_client,
    valid_student
):

    invalid_student = valid_student.copy()

    invalid_student.pop("CGPA")

    response = authenticated_client.post(
        PREDICTION_URL,
        json={
            "student": invalid_student,
            "include_explanation": False
        }
    )

    assert response.status_code == 422


# --------------------------------------------------
# TEST 6: INVALID CGPA
# --------------------------------------------------

def test_invalid_cgpa_rejected(
    authenticated_client,
    valid_student
):

    invalid_student = valid_student.copy()

    invalid_student["CGPA"] = 15.0

    response = authenticated_client.post(
        PREDICTION_URL,
        json={
            "student": invalid_student,
            "include_explanation": False
        }
    )

    assert response.status_code == 422


# --------------------------------------------------
# TEST 7: UNEXPECTED REQUEST FIELD
# --------------------------------------------------

def test_unexpected_request_field_rejected(
    authenticated_client,
    valid_student
):

    invalid_student = valid_student.copy()

    invalid_student["Unknown Feature"] = "unexpected"

    response = authenticated_client.post(
        PREDICTION_URL,
        json={
            "student": invalid_student,
            "include_explanation": False
        }
    )

    assert response.status_code == 422


# --------------------------------------------------
# TEST 8: RESPONSE PROBABILITY AND CLASS CONSISTENCY
# --------------------------------------------------

def test_prediction_response_consistency(
    authenticated_client,
    valid_prediction_request
):

    response = authenticated_client.post(
        PREDICTION_URL,
        json=valid_prediction_request
    )

    assert response.status_code == 200

    data = response.json()
    assert_database_ids(data)

    success_probability = data[
        "internship_success_probability"
    ]

    failure_probability = data[
        "internship_failure_probability"
    ]

    predicted_class = data["predicted_class"]
    threshold = data["classification_threshold"]

    assert abs(
        success_probability + failure_probability - 1.0
    ) < 1e-7

    expected_class = int(
        success_probability >= threshold
    )

    assert predicted_class == expected_class

    expected_label = (
        "Internship Secured"
        if expected_class == 1
        else "Internship Not Secured"
    )

    assert data["predicted_label"] == expected_label



# --------------------------------------------------
# TEST 9: TWO-USER OWNERSHIP ISOLATION
# --------------------------------------------------

def test_two_user_ownership_isolation(
    client,
    valid_prediction_request,
):
    def create_user(email):
        registration = client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "StrongPass123",
            },
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": "StrongPass123",
            },
        )
        assert login.status_code == 200

        return {
            "Authorization": (
                f"Bearer {login.json()['access_token']}"
            )
        }

    # Create two independent users.
    user_a_headers = create_user("owner-a@example.com")
    user_b_headers = create_user("owner-b@example.com")

    # User A creates a student profile and prediction.
    response_a = client.post(
        PREDICTION_URL,
        json=valid_prediction_request,
        headers=user_a_headers,
    )
    assert response_a.status_code == 200
    user_a_data = response_a.json()

    # User B creates a student profile and prediction.
    response_b = client.post(
        PREDICTION_URL,
        json=valid_prediction_request,
        headers=user_b_headers,
    )
    assert response_b.status_code == 200
    user_b_data = response_b.json()

    student_a = user_a_data["student_id"]
    prediction_a = user_a_data["prediction_id"]

    student_b = user_b_data["student_id"]
    prediction_b = user_b_data["prediction_id"]

    # Confirm each user can access their own records.
    assert client.get(
        f"/api/v1/students/{student_a}",
        headers=user_a_headers,
    ).status_code == 200

    assert client.get(
        f"/api/v1/predictions/{prediction_a}",
        headers=user_a_headers,
    ).status_code == 200

    assert client.get(
        f"/api/v1/students/{student_b}/predictions",
        headers=user_b_headers,
    ).status_code == 200

    # User A must not access User B's records.
    assert client.get(
        f"/api/v1/students/{student_b}",
        headers=user_a_headers,
    ).status_code == 404

    assert client.get(
        f"/api/v1/predictions/{prediction_b}",
        headers=user_a_headers,
    ).status_code == 404

    assert client.get(
        f"/api/v1/students/{student_b}/predictions",
        headers=user_a_headers,
    ).status_code == 404

    # User B must not access User A's records.
    assert client.get(
        f"/api/v1/students/{student_a}",
        headers=user_b_headers,
    ).status_code == 404

    assert client.get(
        f"/api/v1/predictions/{prediction_a}",
        headers=user_b_headers,
    ).status_code == 404

    assert client.get(
        f"/api/v1/students/{student_a}/predictions",
        headers=user_b_headers,
    ).status_code == 404


# --------------------------------------------------
# TEST 10: UNAUTHENTICATED RETRIEVAL IS REJECTED
# --------------------------------------------------

def test_unauthenticated_retrieval_is_rejected(client):

    endpoints = [
        "/api/v1/students/1",
        "/api/v1/predictions/1",
        "/api/v1/students/1/predictions",
    ]

    for endpoint in endpoints:
        response = client.get(endpoint)

        assert response.status_code == 401



# --------------------------------------------------
# TEST 11: PROFILE UPDATE OWNERSHIP AND HISTORY
# --------------------------------------------------

def test_profile_update_ownership_and_history(
    client,
    valid_student,
    valid_prediction_request,
):
    def create_user(email):
        registration = client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "StrongPass123",
            },
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": "StrongPass123",
            },
        )
        assert login.status_code == 200

        return {
            "Authorization": (
                f"Bearer {login.json()['access_token']}"
            )
        }

    user_a_headers = create_user("update-a@example.com")
    user_b_headers = create_user("update-b@example.com")

    # Both users create their own student profiles.
    response_a = client.post(
        PREDICTION_URL,
        json=valid_prediction_request,
        headers=user_a_headers,
    )
    assert response_a.status_code == 200
    student_a = response_a.json()["student_id"]

    response_b = client.post(
        PREDICTION_URL,
        json=valid_prediction_request,
        headers=user_b_headers,
    )
    assert response_b.status_code == 200
    student_b = response_b.json()["student_id"]

    # Record User A's prediction history before updating.
    history_url_a = f"/api/v1/students/{student_a}/predictions"

    history_before = client.get(
        history_url_a,
        headers=user_a_headers,
    )
    assert history_before.status_code == 200

    original_prediction = history_before.json()["predictions"][0]

    original_count = history_before.json()["total_predictions"]
    assert original_count == 1

    # User A must not update User B's profile.
    unauthorized_update = client.put(
        f"/api/v1/students/{student_b}",
        json=valid_student,
        headers=user_a_headers,
    )
    assert unauthorized_update.status_code == 404

    # User A updates their own profile.
    updated_student = valid_student.copy()
    updated_student["CGPA"] = 9.0

    own_update = client.put(
        f"/api/v1/students/{student_a}",
        json=updated_student,
        headers=user_a_headers,
    )
    assert own_update.status_code == 200
    assert own_update.json()["cgpa"] == pytest.approx(9.0)

    # User A's prediction history must remain intact.
    history_after = client.get(
        history_url_a,
        headers=user_a_headers,
    )
    assert history_after.status_code == 200
    assert history_after.json()["total_predictions"] == original_count

    updated_history = history_after.json()

    assert updated_history["total_predictions"] == original_count
    assert len(updated_history["predictions"]) == 1

    preserved_prediction = updated_history["predictions"][0]

    assert preserved_prediction["prediction_id"] == (
        original_prediction["prediction_id"]
    )

    assert preserved_prediction["predicted_class"] == (
        original_prediction["predicted_class"]
    )

    assert preserved_prediction["internship_success_probability"] == pytest.approx(
        original_prediction["internship_success_probability"]
    )

    # User B's original profile must remain unchanged.
    user_b_profile = client.get(
        f"/api/v1/students/{student_b}",
        headers=user_b_headers,
    )
    assert user_b_profile.status_code == 200
    assert user_b_profile.json()["cgpa"] == pytest.approx(
        valid_student["CGPA"]
    )



# --------------------------------------------------
# TEST 12: EXPIRED JWT REJECTED
# --------------------------------------------------

def test_expired_jwt_rejected(client):

    expired_token = create_access_token(
        subject="1",
        expires_delta=timedelta(seconds=-10),
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {expired_token}"
        },
    )

    assert response.status_code == 401


# --------------------------------------------------
# TEST 13: INVALID JWT SIGNATURE REJECTED
# --------------------------------------------------

def test_invalid_jwt_signature_rejected(client):

    settings = get_settings()

    forged_token = jwt.encode(
        {
            "sub": "1",
            "iat": 1900000000,
            "exp": 2000000000,
            "type": "access",
        },
        "deliberately-wrong-secret-for-testing",
        algorithm=settings.JWT_ALGORITHM,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {forged_token}"
        },
    )

    assert response.status_code == 401


# --------------------------------------------------
# TEST 14: MALFORMED JWT REJECTED
# --------------------------------------------------

def test_malformed_jwt_rejected(client):

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer this-is-not-a-valid-jwt"
        },
    )

    assert response.status_code == 401



# --------------------------------------------------
# TEST 15: INACTIVE USER TOKEN REJECTED
# --------------------------------------------------

def test_inactive_user_token_rejected(client):
    email = "inactive-user@example.com"
    password = "StrongPass123"

    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
        },
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )
    assert login.status_code == 200

    token = login.json()["access_token"]

    # Deactivate the account inside the test transaction.
    # with next(
    #     app.dependency_overrides[get_db]()
    # ) as db:
    #     user = db.scalar(
    #         select(User).where(User.email == email)
    #     )
    #     assert user is not None

    #     user.is_active = False
    #     db.commit()

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        user = db.scalar(
            select(User).where(User.email == email)
        )

        assert user is not None

        user.is_active = False
        db.commit()

    finally:
        db_generator.close()

        response = client.get(
            "/api/v1/auth/me",
            headers={
                "Authorization": f"Bearer {token}"
            },
        )

    assert response.status_code == 401
