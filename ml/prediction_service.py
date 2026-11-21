
"""
Reusable internship prediction service.

Student profile:
    22 fields, including two diploma fields.

Predictive model:
    20 approved features.
    Diploma Percentage and Has Diploma are excluded.

Uses:
    - Selected fitted scikit-learn pipeline
    - Existing v9 dataset for SHAP background data
    - SHAP LinearExplainer for individual explanations

No model training occurs in this module.
"""

from pathlib import Path
import sys
from threading import RLock
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap

from sklearn.model_selection import train_test_split


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Ensure the shared preprocessing module is importable
# whether this service is imported as ml.prediction_service
# or prediction_service.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.preprocessing import (
    TARGET_COLUMN,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    EXPECTED_FEATURES,
)


DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

MODEL_PATH = (
    PROJECT_ROOT
    / "ml/artifacts/selected_model.joblib"
)

TARGET = TARGET_COLUMN

THRESHOLD = 0.50
BACKGROUND_SIZE = 1000
RANDOM_STATE = 42

# These fields remain part of the student profile,
# but are not predictive model inputs.
EXCLUDED_PROFILE_FEATURES = [
    "Diploma Percentage",
    "Has Diploma",
]

# Complete student profile schema: 20 model features + 2 profile fields.
PROFILE_NUMERIC_FEATURES = [
    "Graduation Year",
    "CGPA",
    "10th Percentage",
    "12th Percentage",
    "Diploma Percentage",
    "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
    "English Communication & Technical Explanation Confidence",
    "Quantitative Aptitude & Logical Reasoning Preparedness",
    "Has Diploma",
]

PROFILE_CATEGORICAL_FEATURES = [
    "Department",
    "Primary Target Roles",
    "Active Backlogs",
    "Highest Contest Rating / Competitive Programming Level",
    "Number of Hackathons or Coding Competitions Participated In",
    "Hackathon / Technical Competition Wins or Finalist Finishes",
    "GitHub Activity & Version Control Usage",
    "Number of Completed Technical Projects on Resume",
    "Highest Complexity Level of Your Best Project",
    "Number of Relevant Technical Certifications Completed",
    "Prior Mini-Internship / Industrial Training / Research Internship",
    "Number of Mock Interviews Taken",
    "Position of Responsibility",
]

EXPECTED_PROFILE_FIELDS = (
    PROFILE_NUMERIC_FEATURES + PROFILE_CATEGORICAL_FEATURES
)


class StudentInputError(ValueError):
    """Raised when submitted student profile data is invalid."""


# Protect lazy initialization when concurrent requests arrive.
_initialization_lock = RLock()

_model = None
_explainer = None
_encoded_feature_names = None


# ============================================================
# SCHEMA VALIDATION
# ============================================================

def validate_internal_feature_schema():
    """Verify the shared preprocessing configuration."""

    if len(EXPECTED_FEATURES) != 20:
        raise RuntimeError(
            f"Expected 20 model features, found {len(EXPECTED_FEATURES)}."
        )

    if EXPECTED_FEATURES != NUMERIC_FEATURES + CATEGORICAL_FEATURES:
        raise RuntimeError(
            "EXPECTED_FEATURES order does not match the shared "
            "numeric and categorical feature configuration."
        )

    if len(EXPECTED_PROFILE_FIELDS) != 22:
        raise RuntimeError(
            "The student profile schema must contain exactly 22 fields."
        )

    if len(set(EXPECTED_PROFILE_FIELDS)) != len(EXPECTED_PROFILE_FIELDS):
        raise RuntimeError("Duplicate student profile fields detected.")

    if set(EXPECTED_FEATURES) & set(EXCLUDED_PROFILE_FEATURES):
        raise RuntimeError(
            "An excluded diploma field appears in the model feature list."
        )

    if set(EXPECTED_PROFILE_FIELDS) != (
        set(EXPECTED_FEATURES) | set(EXCLUDED_PROFILE_FEATURES)
    ):
        raise RuntimeError(
            "The profile schema does not match the 20 model features "
            "plus the two excluded diploma fields."
        )


# ============================================================
# MODEL LOADING
# ============================================================

def get_model():
    """Load and validate the fitted model once."""

    global _model

    if _model is None:
        with _initialization_lock:

            if _model is None:

                validate_internal_feature_schema()

                if not MODEL_PATH.exists():
                    raise FileNotFoundError(
                        f"Model artifact not found: {MODEL_PATH}"
                    )

                loaded_model = joblib.load(MODEL_PATH)

                if not hasattr(loaded_model, "named_steps"):
                    raise TypeError(
                        "Expected a fitted scikit-learn Pipeline."
                    )

                if (
                    "preprocessor" not in loaded_model.named_steps
                    or "classifier" not in loaded_model.named_steps
                ):
                    raise ValueError(
                        "Model must contain preprocessor and classifier steps."
                    )

                preprocessor = loaded_model.named_steps["preprocessor"]
                classifier = loaded_model.named_steps["classifier"]

                if not hasattr(preprocessor, "feature_names_in_"):
                    raise ValueError(
                        "Fitted preprocessor does not expose input feature names."
                    )

                saved_features = list(preprocessor.feature_names_in_)

                if saved_features != EXPECTED_FEATURES:
                    raise ValueError(
                        "Model feature schema does not match the current "
                        "20-feature configuration.\n"
                        f"Saved features: {saved_features}\n"
                        f"Expected features: {EXPECTED_FEATURES}"
                    )

                if any(
                    feature in saved_features
                    for feature in EXCLUDED_PROFILE_FEATURES
                ):
                    raise ValueError(
                        "The model artifact unexpectedly includes "
                        "an excluded diploma feature."
                    )

                if not hasattr(classifier, "classes_"):
                    raise ValueError(
                        "Classifier does not expose fitted class labels."
                    )

                if not np.array_equal(
                    np.asarray(classifier.classes_),
                    np.array([0, 1]),
                ):
                    raise ValueError(
                        "Classifier classes must be ordered exactly as [0, 1]."
                    )

                if not hasattr(classifier, "predict_proba"):
                    raise ValueError(
                        "Classifier must support probability predictions."
                    )

                _model = loaded_model

    return _model


# ============================================================
# INPUT VALIDATION
# ============================================================


def validate_student_input(
    student_data: dict[str, Any],
) -> pd.DataFrame:
    """
    Validate all 22 student profile fields.

    Return exactly 20 predictive features in training order.

    StudentInputError represents invalid user-submitted data.
    Internal configuration errors remain separate exceptions.
    """

    validate_internal_feature_schema()

    if not isinstance(student_data, dict):
        raise StudentInputError(
            "Student input must be a dictionary."
        )

    received_fields = set(student_data.keys())
    expected_fields = set(EXPECTED_PROFILE_FIELDS)

    missing_fields = sorted(expected_fields - received_fields)
    extra_fields = sorted(received_fields - expected_fields)

    if missing_fields or extra_fields:
        details = []

        if missing_fields:
            details.append(f"Missing fields: {missing_fields}")

        if extra_fields:
            details.append(f"Unexpected fields: {extra_fields}")

        raise StudentInputError("; ".join(details))

    validated = {}

    # Numeric validation: all 9 numeric profile fields.
    for feature in PROFILE_NUMERIC_FEATURES:

        value = student_data[feature]

        if isinstance(value, (bool, np.bool_)):
            raise StudentInputError(
                f"{feature} must be numeric, not boolean."
            )

        if not isinstance(
            value,
            (int, float, np.integer, np.floating),
        ):
            raise StudentInputError(
                f"{feature} must be a numeric value."
            )

        numeric_value = float(value)

        if not np.isfinite(numeric_value):
            raise StudentInputError(
                f"{feature} must be finite."
            )

        validated[feature] = numeric_value

    # Numeric ranges and integer requirements.
    numeric_ranges = {
        "Graduation Year": (2021, 2027),
        "CGPA": (5.0, 10.0),
        "10th Percentage": (40.0, 100.0),
        "12th Percentage": (34.79, 100.0),
        "Diploma Percentage": (0.0, 100.0),
        "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)": (2, 5),
        "English Communication & Technical Explanation Confidence": (1, 5),
        "Quantitative Aptitude & Logical Reasoning Preparedness": (1, 5),
        "Has Diploma": (0, 1),
    }

    integer_features = {
        "Graduation Year",
        "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
        "English Communication & Technical Explanation Confidence",
        "Quantitative Aptitude & Logical Reasoning Preparedness",
        "Has Diploma",
    }

    for feature, (minimum, maximum) in numeric_ranges.items():

        value = validated[feature]

        if feature in integer_features and not value.is_integer():
            raise StudentInputError(
                f"{feature} must be an integer."
            )

        if not minimum <= value <= maximum:
            raise StudentInputError(
                f"{feature} must be between {minimum} and {maximum}."
            )

    # Diploma consistency validation.
    has_diploma = int(validated["Has Diploma"])
    diploma_percentage = validated["Diploma Percentage"]

    if has_diploma == 0 and diploma_percentage != 0:
        raise StudentInputError(
            "Diploma Percentage must be 0 when Has Diploma is 0."
        )

    if has_diploma == 1 and diploma_percentage <= 0:
        raise StudentInputError(
            "Diploma Percentage must be greater than 0 "
            "when Has Diploma is 1."
        )

    # Categorical validation: all 13 fields.
    for feature in PROFILE_CATEGORICAL_FEATURES:

        value = student_data[feature]

        if not isinstance(value, str):
            raise StudentInputError(
                f"{feature} must be a string."
            )

        if not value.strip():
            raise StudentInputError(
                f"{feature} cannot be blank."
            )

        # Preserve literal "None" as a valid category.
        validated[feature] = value.strip()

    # Construct exactly 20 predictive model inputs.
    model_input = pd.DataFrame(
        [
            [validated[column] for column in EXPECTED_FEATURES]
        ],
        columns=EXPECTED_FEATURES,
    )

    if list(model_input.columns) != EXPECTED_FEATURES:
        raise RuntimeError(
            "Prediction input feature ordering is incorrect."
        )

    if any(
        feature in model_input.columns
        for feature in EXCLUDED_PROFILE_FEATURES
    ):
        raise RuntimeError(
            "An excluded diploma field entered the prediction input."
        )

    return model_input



# ============================================================
# SHAP EXPLAINER INITIALIZATION
# ============================================================

def get_explainer():
    """Initialize the SHAP LinearExplainer once."""

    global _explainer, _encoded_feature_names

    if _explainer is None:

        with _initialization_lock:

            if _explainer is None:

                if not DATA_PATH.exists():
                    raise FileNotFoundError(
                        f"SHAP background dataset not found: {DATA_PATH}"
                    )

                model = get_model()

                df = pd.read_csv(
                    DATA_PATH,
                    keep_default_na=False,
                )

                if TARGET not in df.columns:
                    raise ValueError(
                        f"Dataset is missing target column: {TARGET}"
                    )

                expected_dataset_columns = (
                    set(EXPECTED_FEATURES)
                    | set(EXCLUDED_PROFILE_FEATURES)
                    | {TARGET}
                )

                if set(df.columns) != expected_dataset_columns:
                    raise ValueError(
                        "SHAP dataset schema does not match the expected "
                        "v9 dataset schema."
                    )

                # Only the 20 model features enter the SHAP background.
                X = df.loc[:, EXPECTED_FEATURES].copy()

                y = pd.to_numeric(
                    df[TARGET],
                    errors="raise",
                ).astype(int)

                if set(y.unique()) != {0, 1}:
                    raise ValueError(
                        "SHAP background target must contain only 0 and 1."
                    )

                X_train, _, _, _ = train_test_split(
                    X,
                    y,
                    test_size=0.20,
                    random_state=RANDOM_STATE,
                    stratify=y,
                )

                background_raw = X_train.iloc[:BACKGROUND_SIZE]

                preprocessor = model.named_steps["preprocessor"]
                classifier = model.named_steps["classifier"]

                background = preprocessor.transform(background_raw)

                encoded_names = (
                    preprocessor.get_feature_names_out().tolist()
                )

                if len(encoded_names) != background.shape[1]:
                    raise ValueError(
                        "Encoded feature names do not match "
                        "the transformed background data."
                    )

                explainer = shap.LinearExplainer(
                    classifier,
                    background,
                )

                # Publish only after successful initialization.
                _encoded_feature_names = encoded_names
                _explainer = explainer

    return _explainer


# ============================================================
# SHAP FEATURE MAPPING
# ============================================================

def aggregate_shap_contributions(
    shap_values: np.ndarray,
) -> list[dict[str, Any]]:
    """
    Aggregate encoded SHAP contributions into the original
    20 model features.

    Contributions are summed, preserving the total SHAP
    contribution in log-odds space.
    """

    if _encoded_feature_names is None:
        raise RuntimeError(
            "SHAP feature names have not been initialized."
        )

    encoded_names = list(_encoded_feature_names)

    if not encoded_names:
        raise ValueError(
            "Encoded SHAP feature names cannot be empty."
        )

    if len(encoded_names) != len(set(encoded_names)):
        raise ValueError(
            "Duplicate encoded SHAP feature names detected."
        )

    try:
        values = np.asarray(shap_values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "SHAP contributions must contain numeric values."
        ) from exc

    if values.ndim == 2 and values.shape[0] == 1:
        values = values[0]

    if values.ndim != 1:
        raise ValueError(
            "SHAP values must represent exactly one sample."
        )

    if len(values) != len(encoded_names):
        raise ValueError(
            "SHAP value count does not match encoded feature count: "
            f"{len(values)} values received, "
            f"{len(encoded_names)} features expected."
        )

    if not np.isfinite(values).all():
        raise ValueError(
            "SHAP contributions contain non-finite values."
        )

    contributions = {
        feature: 0.0
        for feature in EXPECTED_FEATURES
    }

    sorted_features = sorted(
        EXPECTED_FEATURES,
        key=len,
        reverse=True,
    )

    for encoded_name, shap_value in zip(
        encoded_names,
        values,
    ):

        original_name = None

        for feature in sorted_features:

            if (
                encoded_name == feature
                or encoded_name.startswith(feature + "_")
            ):
                original_name = feature
                break

        if original_name is None:
            raise ValueError(
                f"Cannot map encoded SHAP feature: {encoded_name}"
            )

        contributions[original_name] += float(shap_value)

    result = [
        {
            "feature": feature,
            "contribution": float(value),
        }
        for feature, value in contributions.items()
    ]

    return sorted(
        result,
        key=lambda item: abs(item["contribution"]),
        reverse=True,
    )


# ============================================================
# PREDICTION SERVICE
# ============================================================

def predict_student(
    student_data: dict[str, Any],
    include_explanation: bool = True,
) -> dict[str, Any]:
    """
    Predict internship success for one student.

    The input must contain all 22 profile fields.
    Only the 20 approved predictive features reach the model.

    Returns:
        - Probability of internship success
        - Probability of not securing an internship
        - Predicted class
        - Classification threshold
        - Optional SHAP explanation
    """

    if not isinstance(include_explanation, bool):
        raise TypeError(
            "include_explanation must be boolean."
        )

    # Validate profile and construct the 20-feature model input.
    student_df = validate_student_input(student_data)

    model = get_model()

    probabilities = model.predict_proba(student_df)[0]

    if probabilities.shape != (2,):
        raise RuntimeError(
            "Model must return exactly two class probabilities."
        )

    if not np.isfinite(probabilities).all():
        raise RuntimeError(
            "Model returned non-finite probabilities."
        )

    if not np.isclose(probabilities.sum(), 1.0, atol=1e-6):
        raise RuntimeError(
            "Model probabilities do not sum to 1."
        )

    probability_failure = float(probabilities[0])
    probability_success = float(probabilities[1])

    predicted_class = int(
        probability_success >= THRESHOLD
    )

    result = {
        "predicted_class": predicted_class,
        "predicted_label": (
            "Internship Secured"
            if predicted_class == 1
            else "Internship Not Secured"
        ),
        "internship_success_probability": probability_success,
        "internship_failure_probability": probability_failure,
        "classification_threshold": THRESHOLD,
        "model_name": "Logistic Regression",
        "explanation": None,
    }

    if not include_explanation:
        return result

    # --------------------------------------------------------
    # SHAP explanation
    # --------------------------------------------------------

    explainer = get_explainer()

    preprocessor = model.named_steps["preprocessor"]
    classifier = model.named_steps["classifier"]

    transformed_student = preprocessor.transform(student_df)

    shap_result = explainer(transformed_student)

    shap_values = np.asarray(
        shap_result.values,
        dtype=float,
    )[0]

    base_values = np.asarray(
        shap_result.base_values,
        dtype=float,
    ).reshape(-1)

    if base_values.size != 1:
        raise RuntimeError(
            "Expected one SHAP base value for the binary prediction."
        )

    base_value = float(base_values[0])

    decision_score = float(
        classifier.decision_function(transformed_student)[0]
    )

    reconstructed_score = (
        base_value + float(shap_values.sum())
    )

    reconstruction_error = abs(
        decision_score - reconstructed_score
    )

    if not np.isfinite(reconstruction_error):
        raise RuntimeError(
            "SHAP reconstruction error is non-finite."
        )

    if reconstruction_error > 1e-5:
        raise RuntimeError(
            "SHAP reconstruction check failed. "
            f"Error: {reconstruction_error}"
        )

    contributions = aggregate_shap_contributions(
        shap_values
    )

    if len(contributions) != len(EXPECTED_FEATURES):
        raise RuntimeError(
            "SHAP must return exactly 20 original-feature contributions."
        )

    positive = [
        item for item in contributions
        if item["contribution"] > 0
    ]

    negative = [
        item for item in contributions
        if item["contribution"] < 0
    ]

    result["explanation"] = {
        "method": "SHAP LinearExplainer",
        "output_space": "log_odds",
        "base_value_log_odds": base_value,
        "model_decision_score_log_odds": decision_score,
        "reconstruction_error": reconstruction_error,
        "top_positive_contributions": positive[:5],
        "top_negative_contributions": negative[:5],
        "all_feature_contributions": contributions,
        "interpretation_note": (
            "SHAP contributions explain this model's prediction. "
            "They do not establish causal effects. The model was "
            "trained on synthetic labels, which do not establish "
            "real-world recruiter behavior. Diploma Percentage and "
            "Has Diploma are retained in the student profile but "
            "are excluded from model prediction and explanation."
        ),
    }

    return result


# ============================================================
# SERVICE STATUS
# ============================================================

def get_service_status() -> dict[str, Any]:
    """
    Return prediction service readiness information.

    SHAP readiness is reported separately and is not required
    for ordinary predictions.
    """

    model = get_model()

    return {
        "status": "ready",
        "model_loaded": model is not None,
        "shap_initialized": _explainer is not None,
        "model_name": "Logistic Regression",
        "feature_count": len(EXPECTED_FEATURES),
        "threshold": THRESHOLD,
    }
