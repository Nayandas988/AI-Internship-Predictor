import sys
from pathlib import Path

# Add project root to Python import path.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Request,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.auth import router as auth_router
from app.api.retrieval import router as retrieval_router
from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.rate_limiter import (
    RateLimiterUnavailableError,
    consume_rate_limit,
    make_rate_limit_key,
)
from app.database.connection import get_db
from app.models import Prediction, Student, User
from app.schemas.prediction import (
    GuestPredictionResponse,
    ModelStatusResponse,
    PredictionRequest,
    PredictionResponse,
)

from ml.prediction_service import (
    StudentInputError,
    get_service_status,
    predict_student,
)

settings = get_settings()
is_development = settings.APP_ENV == "development"

# ============================================================
# APPLICATION CONFIGURATION
# ============================================================

app = FastAPI(
    title="AI-Based Internship Success Predictor",
    description=(
        "API for internship success prediction "
        "and student readiness analysis."
    ),
    version="1.0.0",
    debug=False,
    docs_url="/docs" if is_development else None,
    redoc_url="/redoc" if is_development else None,
    openapi_url="/openapi.json" if is_development else None,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
    ],
    max_age=600,
)

# ============================================================
# GUEST PREDICTION RATE LIMIT CONFIGURATION
# ============================================================

GUEST_SHORT_WINDOW_SECONDS = 15 * 60
GUEST_SHORT_RATE_LIMIT = 5

GUEST_LONG_WINDOW_SECONDS = 60 * 60
GUEST_LONG_RATE_LIMIT = 20

def get_guest_client_ip(request: Request) -> str:
    """
    Obtain the direct client IP.

    Do not trust forwarded headers unless trusted proxy
    configuration is explicitly implemented.
    """

    if request.client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to determine client address.",
        )

    return request.client.host

def enforce_guest_rate_limits(client_ip: str) -> None:
    """
    Apply independent short-term and long-term guest limits.

    Redis failures fail closed.
    """

    short_key = make_rate_limit_key(
        "guest-predict-short",
        client_ip,
    )

    long_key = make_rate_limit_key(
        "guest-predict-long",
        client_ip,
    )

    try:
        short_result = consume_rate_limit(
            key=short_key,
            limit=GUEST_SHORT_RATE_LIMIT,
            window_seconds=GUEST_SHORT_WINDOW_SECONDS,
        )

        long_result = consume_rate_limit(
            key=long_key,
            limit=GUEST_LONG_RATE_LIMIT,
            window_seconds=GUEST_LONG_WINDOW_SECONDS,
        )

    except RateLimiterUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Prediction service temporarily unavailable.",
        ) from None

    denied_results = [
        result
        for result in (short_result, long_result)
        if not result.allowed
    ]

    if denied_results:
        retry_after = max(
            result.retry_after
            for result in denied_results
        )

        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many guest predictions. Please try again later.",
            headers={
                "Retry-After": str(retry_after),
            },
        )

# ============================================================
# API ROUTERS
# ============================================================

app.include_router(
    retrieval_router,
    prefix="/api/v1",
    tags=["Student Profiles & Prediction History"],
)

app.include_router(
    auth_router,
    prefix="/api/v1",
)

# ============================================================
# ROOT AND HEALTH
# ============================================================

@app.get("/", include_in_schema=False)
def root():
    if is_development:
        return RedirectResponse(url="/docs")

    return {
        "status": "running",
        "application": "AI-Based Internship Success Predictor",
    }

@app.get("/health")
def health_check():
    # Liveness check only. This does not guarantee database readiness.
    return {
        "status": "healthy",
        "application": "AI-Based Internship Success Predictor",
    }

# ============================================================
# MODEL STATUS
# ============================================================

@app.get(
    "/api/v1/model/status",
    response_model=ModelStatusResponse,
)
def model_status():
    return get_service_status()

# ============================================================
# GUEST PREDICTION
# ============================================================

@app.post(
    "/api/v1/guest/predict",
    response_model=GuestPredictionResponse,
)
def guest_predict(
    request: PredictionRequest,
    http_request: Request,
):
    """
    Generate a temporary prediction without authentication.

    This endpoint:
    - Does not require a user account.
    - Does not create a Student record.
    - Does not create a Prediction record.
    - Reuses the existing ML prediction service.
    """

    # 1. Apply guest rate limits.
    client_ip = get_guest_client_ip(http_request)

    enforce_guest_rate_limits(client_ip)

    # 2. Generate prediction using the existing ML service.
    try:
        student_data = request.student.model_dump(
            by_alias=True,
        )

        result = predict_student(
            student_data=student_data,
            include_explanation=request.include_explanation,
        )

    except StudentInputError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The submitted student profile contains invalid data.",
        ) from exc

    except (
        FileNotFoundError,
        RuntimeError,
        ValueError,
        TypeError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Prediction service is currently unavailable.",
        ) from exc

    # 3. Return a guest-specific response.
    # No database session, student record, or prediction record.
    return GuestPredictionResponse(**result)

# ============================================================
# AUTHENTICATED PREDICTION
# ============================================================

@app.post(
    "/api/v1/predict",
    response_model=PredictionResponse,
)
def predict(
    request: PredictionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    # 0. Enforce the maximum of 50 saved predictions per user.
    try:
        # Lock this user's row to prevent concurrent requests
        # from exceeding the prediction limit.
        locked_user = db.scalar(
            select(User)
            .where(User.id == current_user.id)
            .with_for_update()
        )

        if locked_user is None:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account not found.",
            )

        # Count this user's saved prediction records.
        saved_prediction_ids = db.scalars(
            select(Prediction.id)
            .join(Student, Prediction.student_id == Student.id)
            .where(Student.user_id == current_user.id)
            .limit(50)
        ).all()

        if len(saved_prediction_ids) >= 50:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "You have reached the limit of 50 saved predictions. "
                    "Delete an existing prediction to generate and save a new one."
                ),
            )

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify your prediction history limit.",
        ) from exc

    # 1. Generate the ML prediction.
    try:
        student_data = request.student.model_dump(
            by_alias=True,
        )

        result = predict_student(
            student_data=student_data,
            include_explanation=request.include_explanation,
        )

    except StudentInputError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The submitted student profile contains invalid data.",
        ) from exc

    except (
        FileNotFoundError,
        RuntimeError,
        ValueError,
        TypeError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Prediction service is currently unavailable.",
        ) from exc

    # 2. Prepare the profile values for database persistence.
    profile = request.student.model_dump()

    field_mapping = {
        "graduation_year": "graduation_year",
        "department": "department",
        "primary_target_roles": "primary_target_roles",
        "cgpa": "cgpa",
        "tenth_percentage": "tenth_percentage",
        "twelfth_percentage": "twelfth_percentage",
        "diploma_percentage": "diploma_percentage",
        "has_diploma": "has_diploma",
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

    profile_values = {
        db_field: profile[api_field]
        for api_field, db_field in field_mapping.items()
    }

    # 3. Find or create this user's student profile.
    try:
        student = db.scalar(
            select(Student).where(
                Student.user_id == current_user.id
            )
        )

        if student is None:
            try:
                with db.begin_nested():
                    # Populate required fields before flushing.
                    student = Student(
                        user_id=current_user.id,
                        **profile_values,
                    )

                    db.add(student)
                    db.flush()

            except IntegrityError:
                # Another concurrent request may have created
                # this user's profile.
                student = db.scalar(
                    select(Student).where(
                        Student.user_id == current_user.id
                    )
                )

                if student is None:
                    raise

                # Update the profile created by the other request.
                for field, value in profile_values.items():
                    setattr(student, field, value)

        else:
            # Update the existing student profile.
            for field, value in profile_values.items():
                setattr(student, field, value)

        # 4. Create a new prediction history record.
        prediction = Prediction(
            student_id=student.id,
            predicted_class=result["predicted_class"],
            predicted_label=result["predicted_label"],
            internship_success_probability=result[
                "internship_success_probability"
            ],
            internship_failure_probability=result[
                "internship_failure_probability"
            ],
            classification_threshold=result[
                "classification_threshold"
            ],
            model_name=result["model_name"],
            model_version=None,
            explanation=result["explanation"],
            submitted_profile=request.student.model_dump(),
        )

        db.add(prediction)
        db.commit()

        db.refresh(student)
        db.refresh(prediction)

    except SQLAlchemyError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database persistence is currently unavailable.",
        ) from exc

    # 5. Return the saved prediction.
    return PredictionResponse(
        student_id=student.id,
        prediction_id=prediction.id,
        **result,
    )
