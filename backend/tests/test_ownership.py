
import json
from pathlib import Path

import pandas as pd
import pytest

from ml.preprocessing import EXPECTED_FEATURES

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)
TARGET = "Internship_Success"

PREDICTION_URL = "/api/v1/predict"


# @pytest.fixture
# def valid_student():
#     """Load one valid student record from the frozen v9 dataset."""

#     df = pd.read_csv(
#         DATA_PATH,
#         keep_default_na=False,
#     )

#     student = json.loads(
#         df.iloc[0].drop(labels=[TARGET]).to_json()
#     )

#     assert len(student) == 22

#     return student

@pytest.fixture
def valid_student():
    """Load one valid student record from the frozen v9 dataset."""

    df = pd.read_csv(
        DATA_PATH,
        keep_default_na=False,
    )

    student = json.loads(
        df.loc[0, EXPECTED_FEATURES].to_json()
    )

    assert len(student) == 18
    assert list(student.keys()) == EXPECTED_FEATURES

    return student

def register_and_login(client, email):
    """Create a test account and return its JWT access token."""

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

    return login.json()["access_token"]


def make_headers(token):
    return {"Authorization": f"Bearer {token}"}


def submit_prediction(client, token, student):
    """Submit one authenticated prediction."""

    response = client.post(
        PREDICTION_URL,
        json={
            "student": student,
            "include_explanation": False,
        },
        headers=make_headers(token),
    )

    assert response.status_code == 200, response.text

    return response.json()


# --------------------------------------------------
# TEST 1: ONE PROFILE, MULTIPLE PREDICTIONS
# --------------------------------------------------

def test_repeated_predictions_reuse_student_profile(
    client,
    valid_student,
):
    token = register_and_login(
        client,
        "repeat-prediction@example.com",
    )

    first = submit_prediction(client, token, valid_student)

    second_student = valid_student.copy()
    second_student["CGPA"] = 8.0

    second = submit_prediction(client, token, second_student)

    # Both predictions must belong to the same student profile.
    assert first["student_id"] == second["student_id"]

    # Each prediction must have its own database record.
    assert first["prediction_id"] != second["prediction_id"]

    student_id = first["student_id"]

    history = client.get(
        f"/api/v1/students/{student_id}/predictions",
        headers=make_headers(token),
    )

    assert history.status_code == 200

    history_data = history.json()

    assert history_data["student_id"] == student_id
    assert history_data["total_predictions"] == 2
    assert len(history_data["predictions"]) == 2

    history_ids = {
        record["prediction_id"]
        for record in history_data["predictions"]
    }

    assert history_ids == {
        first["prediction_id"],
        second["prediction_id"],
    }

    # The profile must contain the latest submitted information.
    profile = client.get(
        f"/api/v1/students/{student_id}",
        headers=make_headers(token),
    )

    assert profile.status_code == 200
    assert profile.json()["cgpa"] == 8.0


# --------------------------------------------------
# TEST 2: PROFILE UPDATE PRESERVES HISTORY
# --------------------------------------------------

def test_profile_update_preserves_prediction_history(
    client,
    valid_student,
):
    token = register_and_login(
        client,
        "profile-update@example.com",
    )

    prediction = submit_prediction(
        client,
        token,
        valid_student,
    )

    student_id = prediction["student_id"]

    updated_profile = valid_student.copy()
    updated_profile["CGPA"] = 8.5

    response = client.put(
        f"/api/v1/students/{student_id}",
        json=updated_profile,
        headers=make_headers(token),
    )

    assert response.status_code == 200
    assert response.json()["cgpa"] == 8.5

    # The previous prediction must still exist.
    history = client.get(
        f"/api/v1/students/{student_id}/predictions",
        headers=make_headers(token),
    )

    assert history.status_code == 200
    assert history.json()["total_predictions"] == 1

    assert (
        history.json()["predictions"][0]["prediction_id"]
        == prediction["prediction_id"]
    )


# --------------------------------------------------
# TEST 3: CROSS-USER ACCESS IS REJECTED
# --------------------------------------------------

def test_user_cannot_access_another_users_records(
    client,
    valid_student,
):
    user_a_token = register_and_login(
        client,
        "owner-a@example.com",
    )

    user_b_token = register_and_login(
        client,
        "owner-b@example.com",
    )

    # User B creates a profile and prediction.
    user_b_prediction = submit_prediction(
        client,
        user_b_token,
        valid_student,
    )

    student_id = user_b_prediction["student_id"]
    prediction_id = user_b_prediction["prediction_id"]

    user_a_headers = make_headers(user_a_token)

    # User A cannot retrieve User B's profile.
    profile_response = client.get(
        f"/api/v1/students/{student_id}",
        headers=user_a_headers,
    )

    assert profile_response.status_code == 404

    # User A cannot retrieve User B's prediction.
    prediction_response = client.get(
        f"/api/v1/predictions/{prediction_id}",
        headers=user_a_headers,
    )

    assert prediction_response.status_code == 404

    # User A cannot retrieve User B's prediction history.
    history_response = client.get(
        f"/api/v1/students/{student_id}/predictions",
        headers=user_a_headers,
    )

    assert history_response.status_code == 404

    # User A cannot update User B's profile.
    update_response = client.put(
        f"/api/v1/students/{student_id}",
        json=valid_student,
        headers=user_a_headers,
    )

    assert update_response.status_code == 404

    # Confirm that User B's profile was not modified.
    owner_response = client.get(
        f"/api/v1/students/{student_id}",
        headers=make_headers(user_b_token),
    )

    assert owner_response.status_code == 200
    assert owner_response.json()["cgpa"] == valid_student["CGPA"]


# --------------------------------------------------
# TEST 4: PROTECTED ENDPOINTS REQUIRE AUTHENTICATION
# --------------------------------------------------

def test_student_and_prediction_endpoints_require_authentication(
    client,
    valid_student,
):
    token = register_and_login(
        client,
        "unauthorized-check@example.com",
    )

    prediction = submit_prediction(
        client,
        token,
        valid_student,
    )

    student_id = prediction["student_id"]
    prediction_id = prediction["prediction_id"]

    # No Authorization header is supplied.
    assert client.get(
        f"/api/v1/students/{student_id}"
    ).status_code == 401

    assert client.get(
        f"/api/v1/predictions/{prediction_id}"
    ).status_code == 401

    assert client.get(
        f"/api/v1/students/{student_id}/predictions"
    ).status_code == 401

    assert client.put(
        f"/api/v1/students/{student_id}",
        json=valid_student,
    ).status_code == 401

    assert client.post(
        PREDICTION_URL,
        json={
            "student": valid_student,
            "include_explanation": False,
        },
    ).status_code == 401
