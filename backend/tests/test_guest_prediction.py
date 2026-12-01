
import json
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import func, select

from ml.preprocessing import EXPECTED_FEATURES

from app.core.rate_limiter import RateLimiterUnavailableError
from app.main import app
from app.models import Prediction, Student


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)


@pytest.fixture
def valid_student():
    """Load a valid 18-feature profile from the frozen v9 dataset."""

    df = pd.read_csv(DATA_PATH, keep_default_na=False)

    student = json.loads(
        df.loc[0, EXPECTED_FEATURES].to_json()
    )

    assert len(student) == 18
    assert list(student.keys()) == EXPECTED_FEATURES

    return student


def test_guest_prediction_without_authentication_and_without_persistence(
    client,
    db_session,
    valid_student,
):
    """Guest prediction succeeds without authentication or DB records."""

    users_before = db_session.execute(
        select(func.count()).select_from(Student)
    ).scalar_one()

    predictions_before = db_session.execute(
        select(func.count()).select_from(Prediction)
    ).scalar_one()

    response = client.post(
        "/api/v1/guest/predict",
        json={
            "student": valid_student,
            "include_explanation": False,
        },
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["predicted_class"] in (0, 1)
    assert 0 <= data["internship_success_probability"] <= 1
    assert 0 <= data["internship_failure_probability"] <= 1

    assert (
        data["internship_success_probability"]
        + data["internship_failure_probability"]
    ) == pytest.approx(1.0)

    assert data["model_name"] == "LogisticRegression"
    assert data["explanation"] is None

    users_after = db_session.execute(
        select(func.count()).select_from(Student)
    ).scalar_one()

    predictions_after = db_session.execute(
        select(func.count()).select_from(Prediction)
    ).scalar_one()

    assert users_after == users_before
    assert predictions_after == predictions_before


def test_guest_prediction_sixth_request_is_rate_limited(
    client,
    valid_student,
):
    """The sixth guest request within the short window is rejected."""

    payload = {
        "student": valid_student,
        "include_explanation": False,
    }

    for attempt in range(5):
        response = client.post(
            "/api/v1/guest/predict",
            json=payload,
        )

        assert response.status_code == 200, (
            f"Request {attempt + 1} failed: {response.text}"
        )

    blocked_response = client.post(
        "/api/v1/guest/predict",
        json=payload,
    )

    assert blocked_response.status_code == 429

    assert blocked_response.json()["detail"] == (
        "Too many guest predictions. Please try again later."
    )

    assert "Retry-After" in blocked_response.headers


def test_guest_prediction_returns_503_when_redis_is_unavailable(
    client,
    valid_student,
    monkeypatch,
):
    """Guest prediction fails safely when Redis rate limiting is unavailable."""

    import app.main as main_module

    def raise_rate_limiter_error(*args, **kwargs):
        raise RateLimiterUnavailableError(
            "Rate-limiting service is unavailable."
        )

    monkeypatch.setattr(
        main_module,
        "consume_rate_limit",
        raise_rate_limiter_error,
    )

    response = client.post(
        "/api/v1/guest/predict",
        json={
            "student": valid_student,
            "include_explanation": False,
        },
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Prediction service temporarily unavailable."
    )
