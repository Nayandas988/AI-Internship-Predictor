"""
Reusable internship-success prediction service.

Current contract:
    - Exactly 18 student input features.
    - One binary target: Internship_Success (1 = success, 0 = not secured).
    - Four removed profile fields are NOT accepted by this service:
      Graduation Year, Department, Diploma Percentage, Has Diploma.
    - SHAP explains P(Internship_Success=1), on the probability scale.

The fitted model is loaded from ml/artifacts/selected_model.joblib.
No model training occurs in this module.

SHAP implementation:
    - Model-agnostic permutation SHAP.
    - Numeric values remain numeric.
    - Categorical values are represented by integer IDs for masking.
    - Masked categorical IDs are decoded to original category strings
      before calling the fitted preprocessing/model pipeline.
    - The explainer is initialized once and cached.
"""

from __future__ import annotations

from pathlib import Path
import sys
from threading import RLock
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap

from sklearn.model_selection import train_test_split

# ------------------------------------------------------------
# PROJECT PATHS AND SHARED PREPROCESSING SCHEMA
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.preprocessing import (  # noqa: E402
    TARGET_COLUMN,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    EXPECTED_FEATURES,
)

DATA_PATH = (
    PROJECT_ROOT
    / "ml"
    / "data"
    / "raw"
    / "internship_success_dataset_v9_corrected.csv"
)

MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "artifacts"
    / "selected_model.joblib"
)

TARGET = TARGET_COLUMN

# These four columns remain in the frozen v9 dataset/profile history,
# but are excluded from the current 18-feature prediction contract.
EXCLUDED_PROFILE_FEATURES = [
    "Graduation Year",
    "Department",
    "Diploma Percentage",
    "Has Diploma",
]

THRESHOLD = 0.50
BACKGROUND_SIZE = 100
PERMUTATION_COUNT = 10
RANDOM_STATE = 42
RECONSTRUCTION_TOLERANCE = 1e-3

# Exactly the 18 fields accepted by the current student profile API.
# The four legacy fields removed from the frontend are not accepted here.
EXPECTED_PROFILE_FIELDS = list(EXPECTED_FEATURES)

# Six numeric fields in the current shared preprocessing schema.
PROFILE_NUMERIC_FEATURES = list(NUMERIC_FEATURES)

# Twelve categorical fields in the current shared preprocessing schema.
PROFILE_CATEGORICAL_FEATURES = list(CATEGORICAL_FEATURES)

# Lazy initialization and shared explainer protection.
_initialization_lock = RLock()
_explanation_lock = RLock()

_model = None
_explainer = None
_category_to_code: dict[str, dict[Any, int]] | None = None
_code_to_category: dict[str, dict[int, Any]] | None = None
_encoded_feature_names: list[str] | None = None


class StudentInputError(ValueError):
    """Raised when submitted student profile data is invalid."""


# ------------------------------------------------------------
# SCHEMA VALIDATION
# ------------------------------------------------------------

def validate_internal_feature_schema() -> None:
    """Verify the shared 18-feature preprocessing configuration."""

    if len(EXPECTED_FEATURES) != 18:
        raise RuntimeError(
            f"Expected 18 model features, found {len(EXPECTED_FEATURES)}."
        )

    if EXPECTED_FEATURES != NUMERIC_FEATURES + CATEGORICAL_FEATURES:
        raise RuntimeError(
            "EXPECTED_FEATURES order does not match the shared "
            "numeric and categorical feature configuration."
        )

    if len(NUMERIC_FEATURES) != 6:
        raise RuntimeError(
            f"Expected 6 numeric features, found {len(NUMERIC_FEATURES)}."
        )

    if len(CATEGORICAL_FEATURES) != 12:
        raise RuntimeError(
            f"Expected 12 categorical features, found "
            f"{len(CATEGORICAL_FEATURES)}."
        )

    if len(set(EXPECTED_FEATURES)) != 18:
        raise RuntimeError("Duplicate model feature names detected.")

    if set(NUMERIC_FEATURES) & set(CATEGORICAL_FEATURES):
        raise RuntimeError(
            "A feature cannot be both numeric and categorical."
        )


# ------------------------------------------------------------
# MODEL LOADING
# ------------------------------------------------------------

def get_model():
    """Load and validate the fitted 18-feature pipeline once."""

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
                        "18-feature configuration.\n"
                        f"Saved features: {saved_features}\n"
                        f"Expected features: {EXPECTED_FEATURES}"
                    )

                if not np.array_equal(
                    np.asarray(classifier.classes_),
                    np.array([0, 1]),
                ):
                    raise ValueError(
                        "Classifier classes must be ordered exactly as [0, 1]."
                    )

                if not hasattr(loaded_model, "predict_proba"):
                    raise ValueError(
                        "Model pipeline must support predict_proba."
                    )

                _model = loaded_model

    return _model


# ------------------------------------------------------------
# INPUT VALIDATION
# ------------------------------------------------------------

def validate_student_input(
    student_data: dict[str, Any],
) -> pd.DataFrame:
    """
    Validate exactly 18 submitted fields and return them in training order.

    The four removed legacy profile fields are deliberately rejected.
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

    validated: dict[str, Any] = {}

    # Numeric input validation.
    numeric_ranges = {
        "CGPA": (5.0, 10.0),
        "10th Percentage": (40.0, 100.0),
        "12th Percentage": (34.79, 100.0),
        "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)": (2, 5),
        "English Communication & Technical Explanation Confidence": (1, 5),
        "Quantitative Aptitude & Logical Reasoning Preparedness": (1, 5),
    }

    integer_features = {
        "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
        "English Communication & Technical Explanation Confidence",
        "Quantitative Aptitude & Logical Reasoning Preparedness",
    }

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

        if feature not in numeric_ranges:
            raise RuntimeError(
                f"No validation range configured for numeric feature: {feature}"
            )

        minimum, maximum = numeric_ranges[feature]

        if feature in integer_features and not numeric_value.is_integer():
            raise StudentInputError(
                f"{feature} must be an integer."
            )

        if not minimum <= numeric_value <= maximum:
            raise StudentInputError(
                f"{feature} must be between {minimum} and {maximum}."
            )

        validated[feature] = int(numeric_value) if feature in integer_features else numeric_value

    # Categorical input validation.
    for feature in PROFILE_CATEGORICAL_FEATURES:
        value = student_data[feature]

        if not isinstance(value, str):
            raise StudentInputError(
                f"{feature} must be a string."
            )

        value = value.strip()

        if not value:
            raise StudentInputError(
                f"{feature} cannot be blank."
            )

        # Preserve literal "None" as a valid dataset category.
        validated[feature] = value

    model_input = pd.DataFrame(
        [[validated[column] for column in EXPECTED_FEATURES]],
        columns=EXPECTED_FEATURES,
    )

    if list(model_input.columns) != EXPECTED_FEATURES:
        raise RuntimeError(
            "Prediction input feature ordering is incorrect."
        )

    return model_input


# ------------------------------------------------------------
# SHAP CATEGORY ENCODING / DECODING
# ------------------------------------------------------------

def _build_category_maps(
    X_background_source: pd.DataFrame,
) -> tuple[dict[str, dict[Any, int]], dict[str, dict[int, Any]]]:
    """Build stable category-code maps from the full v9 feature data."""

    category_to_code: dict[str, dict[Any, int]] = {}
    code_to_category: dict[str, dict[int, Any]] = {}

    for feature in PROFILE_CATEGORICAL_FEATURES:
        categories = list(pd.unique(X_background_source[feature]))

        category_to_code[feature] = {
            category: code
            for code, category in enumerate(categories)
        }

        code_to_category[feature] = {
            code: category
            for code, category in enumerate(categories)
        }

    return category_to_code, code_to_category


def _encode_for_shap(
    data: pd.DataFrame,
    category_to_code: dict[str, dict[Any, int]],
) -> np.ndarray:
    """Convert original feature columns to a numeric matrix for SHAP."""

    frame = data.loc[:, EXPECTED_FEATURES].copy()
    encoded = pd.DataFrame(index=frame.index)

    for feature in PROFILE_NUMERIC_FEATURES:
        encoded[feature] = pd.to_numeric(
            frame[feature],
            errors="raise",
        ).astype(float)

    for feature in PROFILE_CATEGORICAL_FEATURES:
        mapping = category_to_code[feature]
        codes = frame[feature].map(mapping)

        if codes.isna().any():
            unknown = frame.loc[codes.isna(), feature].unique().tolist()
            raise StudentInputError(
                f"Unknown category for {feature}: {unknown}"
            )

        encoded[feature] = codes.astype(float)

    encoded = encoded.loc[:, EXPECTED_FEATURES]
    values = encoded.to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError("Encoded SHAP input contains non-finite values.")

    return values


def _decode_shap_input(
    encoded_data: np.ndarray,
    code_to_category: dict[str, dict[int, Any]],
) -> pd.DataFrame:
    """Decode numeric SHAP inputs into original model input values."""

    values = np.asarray(encoded_data, dtype=float)

    if values.ndim == 1:
        values = values.reshape(1, -1)

    if values.ndim != 2 or values.shape[1] != len(EXPECTED_FEATURES):
        raise ValueError(
            f"Unexpected SHAP input shape: {values.shape}; expected (*, 18)."
        )

    decoded = pd.DataFrame(
        index=range(values.shape[0]),
        columns=EXPECTED_FEATURES,
    )

    feature_positions = {
        feature: index
        for index, feature in enumerate(EXPECTED_FEATURES)
    }

    for feature in PROFILE_NUMERIC_FEATURES:
        position = feature_positions[feature]
        decoded[feature] = values[:, position]

    for feature in PROFILE_CATEGORICAL_FEATURES:
        position = feature_positions[feature]
        valid_codes = code_to_category[feature]
        decoded_values = []

        for raw_code in values[:, position]:
            code = int(round(float(raw_code)))

            if not np.isclose(raw_code, code, atol=1e-8):
                raise ValueError(
                    f"SHAP generated a non-integer category code "
                    f"for {feature}: {raw_code}"
                )

            if code not in valid_codes:
                raise ValueError(
                    f"SHAP generated unknown category code {code} "
                    f"for {feature}."
                )

            decoded_values.append(valid_codes[code])

        decoded[feature] = decoded_values

    for feature in PROFILE_NUMERIC_FEATURES:
        decoded[feature] = pd.to_numeric(
            decoded[feature],
            errors="raise",
        )

    return decoded.loc[:, EXPECTED_FEATURES]


def _make_success_probability_predictor(
    model,
    code_to_category: dict[str, dict[int, Any]],
):
    """Create a callable returning P(Internship_Success=1)."""

    def predict_success_probability(encoded_data: np.ndarray) -> np.ndarray:
        model_input = _decode_shap_input(
            encoded_data,
            code_to_category,
        )

        probabilities = model.predict_proba(model_input)

        if probabilities.ndim != 2 or probabilities.shape[1] != 2:
            raise RuntimeError(
                "Model must return two class probabilities."
            )

        return probabilities[:, 1]

    return predict_success_probability


# ------------------------------------------------------------
# SHAP EXPLAINER INITIALIZATION
# ------------------------------------------------------------

def get_explainer():
    """Initialize and cache the probability-scale permutation explainer."""

    global _explainer, _category_to_code, _code_to_category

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

                expected_dataset_columns = (
                    set(EXPECTED_FEATURES)
                    | set(EXCLUDED_PROFILE_FEATURES)
                    | {TARGET}
                )

                if set(df.columns) != expected_dataset_columns:
                    raise ValueError(
                        "SHAP dataset schema does not match the current "
                        "v9 model feature schema.\n"
                        f"Missing: {sorted(expected_dataset_columns - set(df.columns))}\n"
                        f"Unexpected: {sorted(set(df.columns) - expected_dataset_columns)}"
                    )

                X = df.loc[:, EXPECTED_FEATURES].copy()

                for feature in PROFILE_NUMERIC_FEATURES:
                    X[feature] = pd.to_numeric(
                        X[feature],
                        errors="raise",
                    )

                # Reproduce the same training split used by train_models.py.
                y = pd.to_numeric(
                    df[TARGET],
                    errors="raise",
                ).astype(int)

                X_train, _, _, _ = train_test_split(
                    X,
                    y,
                    test_size=0.20,
                    random_state=RANDOM_STATE,
                    stratify=y,
                )

                # Category maps use observed v9 categories. The SHAP
                # background itself is sampled only from training rows.
                category_to_code, code_to_category = _build_category_maps(X)

                background_size = min(
                    BACKGROUND_SIZE,
                    len(X_train),
                )

                background_raw = X_train.sample(
                    n=background_size,
                    random_state=RANDOM_STATE,
                )

                background_encoded = _encode_for_shap(
                    background_raw,
                    category_to_code,
                )

                masker = shap.maskers.Independent(background_encoded)

                predictor = _make_success_probability_predictor(
                    model,
                    code_to_category,
                )

                explainer = shap.Explainer(
                    predictor,
                    masker,
                    algorithm="permutation",
                    feature_names=EXPECTED_FEATURES,
                )

                # Publish shared objects only after successful initialization.
                _category_to_code = category_to_code
                _code_to_category = code_to_category
                _explainer = explainer

    return _explainer


# ------------------------------------------------------------
# SHAP CONTRIBUTION AGGREGATION
# ------------------------------------------------------------

def aggregate_shap_contributions(
    shap_values: np.ndarray,
) -> list[dict[str, Any]]:
    """
    Return one contribution per original model feature.

    The current explainer operates on the original 18 input columns,
    so no one-hot encoded feature-name mapping is necessary.
    """

    values = np.asarray(shap_values, dtype=float)

    if values.ndim == 2 and values.shape[0] == 1:
        values = values[0]

    if values.ndim != 1 or len(values) != len(EXPECTED_FEATURES):
        raise ValueError(
            "SHAP must return exactly one contribution for each of "
            f"the {len(EXPECTED_FEATURES)} original features; "
            f"received shape {values.shape}."
        )

    if not np.isfinite(values).all():
        raise ValueError("SHAP contributions contain non-finite values.")

    contributions = [
        {
            "feature": feature,
            "contribution": float(value),
        }
        for feature, value in zip(EXPECTED_FEATURES, values)
    ]

    return sorted(
        contributions,
        key=lambda item: abs(item["contribution"]),
        reverse=True,
    )


# ------------------------------------------------------------
# PREDICTION SERVICE
# ------------------------------------------------------------

def predict_student(
    student_data: dict[str, Any],
    include_explanation: bool = True,
) -> dict[str, Any]:
    """
    Predict internship success for one student.

    Input:
        Exactly 18 fields from EXPECTED_FEATURES.

    Returns:
        - Predicted class and label.
        - Success and failure probabilities.
        - Classification threshold.
        - Optional probability-scale permutation SHAP explanation.
    """

    if not isinstance(include_explanation, bool):
        raise TypeError("include_explanation must be boolean.")

    student_df = validate_student_input(student_data)
    model = get_model()

    probabilities = np.asarray(
        model.predict_proba(student_df)[0],
        dtype=float,
    )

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

    classifier = model.named_steps["classifier"]
    model_name = type(classifier).__name__

    result: dict[str, Any] = {
        "predicted_class": predicted_class,
        "predicted_label": (
            "Internship Secured"
            if predicted_class == 1
            else "Internship Not Secured"
        ),
        "internship_success_probability": probability_success,
        "internship_failure_probability": probability_failure,
        "classification_threshold": THRESHOLD,
        "model_name": model_name,
        "explanation": None,
    }

    if not include_explanation:
        return result

    explainer = get_explainer()

    if _category_to_code is None or _code_to_category is None:
        raise RuntimeError(
            "SHAP category mappings were not initialized."
        )

    student_encoded = _encode_for_shap(
        student_df,
        _category_to_code,
    )

    max_evals = (
        (2 * len(EXPECTED_FEATURES) + 1)
        * PERMUTATION_COUNT
    )

    # SHAP's explainer is cached. Serialize calls against the shared
    # explainer/masker to avoid concurrent mutation concerns.
    with _explanation_lock:
        shap_result = explainer(
            student_encoded,
            max_evals=max_evals,
        )

    shap_values_array = np.asarray(
        shap_result.values,
        dtype=float,
    )

    if shap_values_array.ndim == 2:
        shap_values = shap_values_array[0]
    elif shap_values_array.ndim == 1:
        shap_values = shap_values_array
    else:
        raise RuntimeError(
            f"Unexpected SHAP value shape: {shap_values_array.shape}"
        )

    base_values = np.asarray(
        shap_result.base_values,
        dtype=float,
    ).reshape(-1)

    if base_values.size != 1:
        raise RuntimeError(
            "Expected one SHAP base value for the success-probability output."
        )

    base_value = float(base_values[0])

    reconstructed_probability = (
        base_value + float(shap_values.sum())
    )

    reconstruction_error = abs(
        probability_success - reconstructed_probability
    )

    if not np.isfinite(reconstruction_error):
        raise RuntimeError(
            "SHAP reconstruction error is non-finite."
        )

    if reconstruction_error > RECONSTRUCTION_TOLERANCE:
        raise RuntimeError(
            "SHAP probability reconstruction check failed. "
            f"Model probability={probability_success:.8f}, "
            f"reconstructed={reconstructed_probability:.8f}, "
            f"error={reconstruction_error:.8f}."
        )

    contributions = aggregate_shap_contributions(shap_values)

    if len(contributions) != len(EXPECTED_FEATURES):
        raise RuntimeError(
            "SHAP must return exactly 18 original-feature contributions."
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
        "method": "Permutation SHAP",
        "output_space": "probability",
        "explained_output": "P(Internship_Success=1)",
        "base_value_probability": base_value,
        "model_prediction_probability": probability_success,
        "reconstructed_probability": reconstructed_probability,
        "reconstruction_error": reconstruction_error,
        "background_size": BACKGROUND_SIZE,
        "permutation_count": PERMUTATION_COUNT,
        "top_positive_contributions": positive[:5],
        "top_negative_contributions": negative[:5],
        "all_feature_contributions": contributions,
        "interpretation_note": (
            "SHAP contributions explain this model's predicted "
            "Internship_Success=1 probability. Positive contributions "
            "increase and negative contributions decrease the predicted "
            "probability relative to the explainer baseline. These are "
            "model attributions, not causal effects. Categorical inputs "
            "are masked as whole features using observed category IDs and "
            "decoded before prediction. The model was trained on synthetic "
            "labels, which do not establish real-world recruiter behavior."
        ),
    }

    return result


# ------------------------------------------------------------
# SERVICE STATUS
# ------------------------------------------------------------

def get_service_status() -> dict[str, Any]:
    """
    Return prediction service readiness.

    SHAP readiness is reported separately and is not required for
    ordinary predictions without explanations.
    """

    model = get_model()
    classifier = model.named_steps["classifier"]

    return {
        "status": "ready",
        "model_loaded": model is not None,
        "shap_initialized": _explainer is not None,
        "model_name": type(classifier).__name__,
        "feature_count": len(EXPECTED_FEATURES),
        "numeric_feature_count": len(NUMERIC_FEATURES),
        "categorical_feature_count": len(CATEGORICAL_FEATURES),
        "threshold": THRESHOLD,
    }



# """
# Reusable internship prediction service.

# Student profile:
#     22 fields, including two diploma fields.

# Predictive model:
#     20 approved features.
#     Diploma Percentage and Has Diploma are excluded.

# Uses:
#     - Selected fitted scikit-learn pipeline
#     - Existing v9 dataset for SHAP background data
#     - SHAP LinearExplainer for individual explanations

# No model training occurs in this module.
# """

# from pathlib import Path
# import sys
# from threading import RLock
# from typing import Any

# import joblib
# import numpy as np
# import pandas as pd
# import shap

# from sklearn.model_selection import train_test_split


# # ============================================================
# # CONFIGURATION
# # ============================================================

# PROJECT_ROOT = Path(__file__).resolve().parents[1]

# # Ensure the shared preprocessing module is importable
# # whether this service is imported as ml.prediction_service
# # or prediction_service.
# if str(PROJECT_ROOT) not in sys.path:
#     sys.path.insert(0, str(PROJECT_ROOT))

# from ml.preprocessing import (
#     TARGET_COLUMN,
#     NUMERIC_FEATURES,
#     CATEGORICAL_FEATURES,
#     EXPECTED_FEATURES,
# )


# DATA_PATH = (
#     PROJECT_ROOT
#     / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
# )

# MODEL_PATH = (
#     PROJECT_ROOT
#     / "ml/artifacts/selected_model.joblib"
# )

# TARGET = TARGET_COLUMN

# THRESHOLD = 0.50
# BACKGROUND_SIZE = 1000
# RANDOM_STATE = 42

# # These fields remain part of the student profile,
# # but are not predictive model inputs.
# EXCLUDED_PROFILE_FEATURES = [
#     "Diploma Percentage",
#     "Has Diploma",
# ]

# # Complete student profile schema: 20 model features + 2 profile fields.
# PROFILE_NUMERIC_FEATURES = [
#     "Graduation Year",
#     "CGPA",
#     "10th Percentage",
#     "12th Percentage",
#     "Diploma Percentage",
#     "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
#     "English Communication & Technical Explanation Confidence",
#     "Quantitative Aptitude & Logical Reasoning Preparedness",
#     "Has Diploma",
# ]

# PROFILE_CATEGORICAL_FEATURES = [
#     "Department",
#     "Primary Target Roles",
#     "Active Backlogs",
#     "Highest Contest Rating / Competitive Programming Level",
#     "Number of Hackathons or Coding Competitions Participated In",
#     "Hackathon / Technical Competition Wins or Finalist Finishes",
#     "GitHub Activity & Version Control Usage",
#     "Number of Completed Technical Projects on Resume",
#     "Highest Complexity Level of Your Best Project",
#     "Number of Relevant Technical Certifications Completed",
#     "Prior Mini-Internship / Industrial Training / Research Internship",
#     "Number of Mock Interviews Taken",
#     "Position of Responsibility",
# ]

# EXPECTED_PROFILE_FIELDS = (
#     PROFILE_NUMERIC_FEATURES + PROFILE_CATEGORICAL_FEATURES
# )


# class StudentInputError(ValueError):
#     """Raised when submitted student profile data is invalid."""


# # Protect lazy initialization when concurrent requests arrive.
# _initialization_lock = RLock()

# _model = None
# _explainer = None
# _encoded_feature_names = None


# # ============================================================
# # SCHEMA VALIDATION
# # ============================================================

# def validate_internal_feature_schema():
#     """Verify the shared preprocessing configuration."""

#     if len(EXPECTED_FEATURES) != 20:
#         raise RuntimeError(
#             f"Expected 20 model features, found {len(EXPECTED_FEATURES)}."
#         )

#     if EXPECTED_FEATURES != NUMERIC_FEATURES + CATEGORICAL_FEATURES:
#         raise RuntimeError(
#             "EXPECTED_FEATURES order does not match the shared "
#             "numeric and categorical feature configuration."
#         )

#     if len(EXPECTED_PROFILE_FIELDS) != 22:
#         raise RuntimeError(
#             "The student profile schema must contain exactly 22 fields."
#         )

#     if len(set(EXPECTED_PROFILE_FIELDS)) != len(EXPECTED_PROFILE_FIELDS):
#         raise RuntimeError("Duplicate student profile fields detected.")

#     if set(EXPECTED_FEATURES) & set(EXCLUDED_PROFILE_FEATURES):
#         raise RuntimeError(
#             "An excluded diploma field appears in the model feature list."
#         )

#     if set(EXPECTED_PROFILE_FIELDS) != (
#         set(EXPECTED_FEATURES) | set(EXCLUDED_PROFILE_FEATURES)
#     ):
#         raise RuntimeError(
#             "The profile schema does not match the 20 model features "
#             "plus the two excluded diploma fields."
#         )


# # ============================================================
# # MODEL LOADING
# # ============================================================

# def get_model():
#     """Load and validate the fitted model once."""

#     global _model

#     if _model is None:
#         with _initialization_lock:

#             if _model is None:

#                 validate_internal_feature_schema()

#                 if not MODEL_PATH.exists():
#                     raise FileNotFoundError(
#                         f"Model artifact not found: {MODEL_PATH}"
#                     )

#                 loaded_model = joblib.load(MODEL_PATH)

#                 if not hasattr(loaded_model, "named_steps"):
#                     raise TypeError(
#                         "Expected a fitted scikit-learn Pipeline."
#                     )

#                 if (
#                     "preprocessor" not in loaded_model.named_steps
#                     or "classifier" not in loaded_model.named_steps
#                 ):
#                     raise ValueError(
#                         "Model must contain preprocessor and classifier steps."
#                     )

#                 preprocessor = loaded_model.named_steps["preprocessor"]
#                 classifier = loaded_model.named_steps["classifier"]

#                 if not hasattr(preprocessor, "feature_names_in_"):
#                     raise ValueError(
#                         "Fitted preprocessor does not expose input feature names."
#                     )

#                 saved_features = list(preprocessor.feature_names_in_)

#                 if saved_features != EXPECTED_FEATURES:
#                     raise ValueError(
#                         "Model feature schema does not match the current "
#                         "20-feature configuration.\n"
#                         f"Saved features: {saved_features}\n"
#                         f"Expected features: {EXPECTED_FEATURES}"
#                     )

#                 if any(
#                     feature in saved_features
#                     for feature in EXCLUDED_PROFILE_FEATURES
#                 ):
#                     raise ValueError(
#                         "The model artifact unexpectedly includes "
#                         "an excluded diploma feature."
#                     )

#                 if not hasattr(classifier, "classes_"):
#                     raise ValueError(
#                         "Classifier does not expose fitted class labels."
#                     )

#                 if not np.array_equal(
#                     np.asarray(classifier.classes_),
#                     np.array([0, 1]),
#                 ):
#                     raise ValueError(
#                         "Classifier classes must be ordered exactly as [0, 1]."
#                     )

#                 if not hasattr(classifier, "predict_proba"):
#                     raise ValueError(
#                         "Classifier must support probability predictions."
#                     )

#                 _model = loaded_model

#     return _model


# # ============================================================
# # INPUT VALIDATION
# # ============================================================


# def validate_student_input(
#     student_data: dict[str, Any],
# ) -> pd.DataFrame:
#     """
#     Validate all 22 student profile fields.

#     Return exactly 20 predictive features in training order.

#     StudentInputError represents invalid user-submitted data.
#     Internal configuration errors remain separate exceptions.
#     """

#     validate_internal_feature_schema()

#     if not isinstance(student_data, dict):
#         raise StudentInputError(
#             "Student input must be a dictionary."
#         )

#     received_fields = set(student_data.keys())
#     expected_fields = set(EXPECTED_PROFILE_FIELDS)

#     missing_fields = sorted(expected_fields - received_fields)
#     extra_fields = sorted(received_fields - expected_fields)

#     if missing_fields or extra_fields:
#         details = []

#         if missing_fields:
#             details.append(f"Missing fields: {missing_fields}")

#         if extra_fields:
#             details.append(f"Unexpected fields: {extra_fields}")

#         raise StudentInputError("; ".join(details))

#     validated = {}

#     # Numeric validation: all 9 numeric profile fields.
#     for feature in PROFILE_NUMERIC_FEATURES:

#         value = student_data[feature]

#         if isinstance(value, (bool, np.bool_)):
#             raise StudentInputError(
#                 f"{feature} must be numeric, not boolean."
#             )

#         if not isinstance(
#             value,
#             (int, float, np.integer, np.floating),
#         ):
#             raise StudentInputError(
#                 f"{feature} must be a numeric value."
#             )

#         numeric_value = float(value)

#         if not np.isfinite(numeric_value):
#             raise StudentInputError(
#                 f"{feature} must be finite."
#             )

#         validated[feature] = numeric_value

#     # Numeric ranges and integer requirements.
#     numeric_ranges = {
#         "Graduation Year": (2021, 2027),
#         "CGPA": (5.0, 10.0),
#         "10th Percentage": (40.0, 100.0),
#         "12th Percentage": (34.79, 100.0),
#         "Diploma Percentage": (0.0, 100.0),
#         "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)": (2, 5),
#         "English Communication & Technical Explanation Confidence": (1, 5),
#         "Quantitative Aptitude & Logical Reasoning Preparedness": (1, 5),
#         "Has Diploma": (0, 1),
#     }

#     integer_features = {
#         "Graduation Year",
#         "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
#         "English Communication & Technical Explanation Confidence",
#         "Quantitative Aptitude & Logical Reasoning Preparedness",
#         "Has Diploma",
#     }

#     for feature, (minimum, maximum) in numeric_ranges.items():

#         value = validated[feature]

#         if feature in integer_features and not value.is_integer():
#             raise StudentInputError(
#                 f"{feature} must be an integer."
#             )

#         if not minimum <= value <= maximum:
#             raise StudentInputError(
#                 f"{feature} must be between {minimum} and {maximum}."
#             )

#     # Diploma consistency validation.
#     has_diploma = int(validated["Has Diploma"])
#     diploma_percentage = validated["Diploma Percentage"]

#     if has_diploma == 0 and diploma_percentage != 0:
#         raise StudentInputError(
#             "Diploma Percentage must be 0 when Has Diploma is 0."
#         )

#     if has_diploma == 1 and diploma_percentage <= 0:
#         raise StudentInputError(
#             "Diploma Percentage must be greater than 0 "
#             "when Has Diploma is 1."
#         )

#     # Categorical validation: all 13 fields.
#     for feature in PROFILE_CATEGORICAL_FEATURES:

#         value = student_data[feature]

#         if not isinstance(value, str):
#             raise StudentInputError(
#                 f"{feature} must be a string."
#             )

#         if not value.strip():
#             raise StudentInputError(
#                 f"{feature} cannot be blank."
#             )

#         # Preserve literal "None" as a valid category.
#         validated[feature] = value.strip()

#     # Construct exactly 20 predictive model inputs.
#     model_input = pd.DataFrame(
#         [
#             [validated[column] for column in EXPECTED_FEATURES]
#         ],
#         columns=EXPECTED_FEATURES,
#     )

#     if list(model_input.columns) != EXPECTED_FEATURES:
#         raise RuntimeError(
#             "Prediction input feature ordering is incorrect."
#         )

#     if any(
#         feature in model_input.columns
#         for feature in EXCLUDED_PROFILE_FEATURES
#     ):
#         raise RuntimeError(
#             "An excluded diploma field entered the prediction input."
#         )

#     return model_input



# # ============================================================
# # SHAP EXPLAINER INITIALIZATION
# # ============================================================

# def get_explainer():
#     """Initialize the SHAP LinearExplainer once."""

#     global _explainer, _encoded_feature_names

#     if _explainer is None:

#         with _initialization_lock:

#             if _explainer is None:

#                 if not DATA_PATH.exists():
#                     raise FileNotFoundError(
#                         f"SHAP background dataset not found: {DATA_PATH}"
#                     )

#                 model = get_model()

#                 df = pd.read_csv(
#                     DATA_PATH,
#                     keep_default_na=False,
#                 )

#                 if TARGET not in df.columns:
#                     raise ValueError(
#                         f"Dataset is missing target column: {TARGET}"
#                     )

#                 expected_dataset_columns = (
#                     set(EXPECTED_FEATURES)
#                     | set(EXCLUDED_PROFILE_FEATURES)
#                     | {TARGET}
#                 )

#                 if set(df.columns) != expected_dataset_columns:
#                     raise ValueError(
#                         "SHAP dataset schema does not match the expected "
#                         "v9 dataset schema."
#                     )

#                 # Only the 20 model features enter the SHAP background.
#                 X = df.loc[:, EXPECTED_FEATURES].copy()

#                 y = pd.to_numeric(
#                     df[TARGET],
#                     errors="raise",
#                 ).astype(int)

#                 if set(y.unique()) != {0, 1}:
#                     raise ValueError(
#                         "SHAP background target must contain only 0 and 1."
#                     )

#                 X_train, _, _, _ = train_test_split(
#                     X,
#                     y,
#                     test_size=0.20,
#                     random_state=RANDOM_STATE,
#                     stratify=y,
#                 )

#                 background_raw = X_train.iloc[:BACKGROUND_SIZE]

#                 preprocessor = model.named_steps["preprocessor"]
#                 classifier = model.named_steps["classifier"]

#                 background = preprocessor.transform(background_raw)

#                 encoded_names = (
#                     preprocessor.get_feature_names_out().tolist()
#                 )

#                 if len(encoded_names) != background.shape[1]:
#                     raise ValueError(
#                         "Encoded feature names do not match "
#                         "the transformed background data."
#                     )

#                 explainer = shap.LinearExplainer(
#                     classifier,
#                     background,
#                 )

#                 # Publish only after successful initialization.
#                 _encoded_feature_names = encoded_names
#                 _explainer = explainer

#     return _explainer


# # ============================================================
# # SHAP FEATURE MAPPING
# # ============================================================

# def aggregate_shap_contributions(
#     shap_values: np.ndarray,
# ) -> list[dict[str, Any]]:
#     """
#     Aggregate encoded SHAP contributions into the original
#     20 model features.

#     Contributions are summed, preserving the total SHAP
#     contribution in log-odds space.
#     """

#     if _encoded_feature_names is None:
#         raise RuntimeError(
#             "SHAP feature names have not been initialized."
#         )

#     encoded_names = list(_encoded_feature_names)

#     if not encoded_names:
#         raise ValueError(
#             "Encoded SHAP feature names cannot be empty."
#         )

#     if len(encoded_names) != len(set(encoded_names)):
#         raise ValueError(
#             "Duplicate encoded SHAP feature names detected."
#         )

#     try:
#         values = np.asarray(shap_values, dtype=float)
#     except (TypeError, ValueError) as exc:
#         raise ValueError(
#             "SHAP contributions must contain numeric values."
#         ) from exc

#     if values.ndim == 2 and values.shape[0] == 1:
#         values = values[0]

#     if values.ndim != 1:
#         raise ValueError(
#             "SHAP values must represent exactly one sample."
#         )

#     if len(values) != len(encoded_names):
#         raise ValueError(
#             "SHAP value count does not match encoded feature count: "
#             f"{len(values)} values received, "
#             f"{len(encoded_names)} features expected."
#         )

#     if not np.isfinite(values).all():
#         raise ValueError(
#             "SHAP contributions contain non-finite values."
#         )

#     contributions = {
#         feature: 0.0
#         for feature in EXPECTED_FEATURES
#     }

#     sorted_features = sorted(
#         EXPECTED_FEATURES,
#         key=len,
#         reverse=True,
#     )

#     for encoded_name, shap_value in zip(
#         encoded_names,
#         values,
#     ):

#         original_name = None

#         for feature in sorted_features:

#             if (
#                 encoded_name == feature
#                 or encoded_name.startswith(feature + "_")
#             ):
#                 original_name = feature
#                 break

#         if original_name is None:
#             raise ValueError(
#                 f"Cannot map encoded SHAP feature: {encoded_name}"
#             )

#         contributions[original_name] += float(shap_value)

#     result = [
#         {
#             "feature": feature,
#             "contribution": float(value),
#         }
#         for feature, value in contributions.items()
#     ]

#     return sorted(
#         result,
#         key=lambda item: abs(item["contribution"]),
#         reverse=True,
#     )


# # ============================================================
# # PREDICTION SERVICE
# # ============================================================

# def predict_student(
#     student_data: dict[str, Any],
#     include_explanation: bool = True,
# ) -> dict[str, Any]:
#     """
#     Predict internship success for one student.

#     The input must contain all 22 profile fields.
#     Only the 20 approved predictive features reach the model.

#     Returns:
#         - Probability of internship success
#         - Probability of not securing an internship
#         - Predicted class
#         - Classification threshold
#         - Optional SHAP explanation
#     """

#     if not isinstance(include_explanation, bool):
#         raise TypeError(
#             "include_explanation must be boolean."
#         )

#     # Validate profile and construct the 20-feature model input.
#     student_df = validate_student_input(student_data)

#     model = get_model()

#     probabilities = model.predict_proba(student_df)[0]

#     if probabilities.shape != (2,):
#         raise RuntimeError(
#             "Model must return exactly two class probabilities."
#         )

#     if not np.isfinite(probabilities).all():
#         raise RuntimeError(
#             "Model returned non-finite probabilities."
#         )

#     if not np.isclose(probabilities.sum(), 1.0, atol=1e-6):
#         raise RuntimeError(
#             "Model probabilities do not sum to 1."
#         )

#     probability_failure = float(probabilities[0])
#     probability_success = float(probabilities[1])

#     predicted_class = int(
#         probability_success >= THRESHOLD
#     )

#     result = {
#         "predicted_class": predicted_class,
#         "predicted_label": (
#             "Internship Secured"
#             if predicted_class == 1
#             else "Internship Not Secured"
#         ),
#         "internship_success_probability": probability_success,
#         "internship_failure_probability": probability_failure,
#         "classification_threshold": THRESHOLD,
#         "model_name": "Logistic Regression",
#         "explanation": None,
#     }

#     if not include_explanation:
#         return result

#     # --------------------------------------------------------
#     # SHAP explanation
#     # --------------------------------------------------------

#     explainer = get_explainer()

#     preprocessor = model.named_steps["preprocessor"]
#     classifier = model.named_steps["classifier"]

#     transformed_student = preprocessor.transform(student_df)

#     shap_result = explainer(transformed_student)

#     shap_values = np.asarray(
#         shap_result.values,
#         dtype=float,
#     )[0]

#     base_values = np.asarray(
#         shap_result.base_values,
#         dtype=float,
#     ).reshape(-1)

#     if base_values.size != 1:
#         raise RuntimeError(
#             "Expected one SHAP base value for the binary prediction."
#         )

#     base_value = float(base_values[0])

#     decision_score = float(
#         classifier.decision_function(transformed_student)[0]
#     )

#     reconstructed_score = (
#         base_value + float(shap_values.sum())
#     )

#     reconstruction_error = abs(
#         decision_score - reconstructed_score
#     )

#     if not np.isfinite(reconstruction_error):
#         raise RuntimeError(
#             "SHAP reconstruction error is non-finite."
#         )

#     if reconstruction_error > 1e-5:
#         raise RuntimeError(
#             "SHAP reconstruction check failed. "
#             f"Error: {reconstruction_error}"
#         )

#     contributions = aggregate_shap_contributions(
#         shap_values
#     )

#     if len(contributions) != len(EXPECTED_FEATURES):
#         raise RuntimeError(
#             "SHAP must return exactly 20 original-feature contributions."
#         )

#     positive = [
#         item for item in contributions
#         if item["contribution"] > 0
#     ]

#     negative = [
#         item for item in contributions
#         if item["contribution"] < 0
#     ]

#     result["explanation"] = {
#         "method": "SHAP LinearExplainer",
#         "output_space": "log_odds",
#         "base_value_log_odds": base_value,
#         "model_decision_score_log_odds": decision_score,
#         "reconstruction_error": reconstruction_error,
#         "top_positive_contributions": positive[:5],
#         "top_negative_contributions": negative[:5],
#         "all_feature_contributions": contributions,
#         "interpretation_note": (
#             "SHAP contributions explain this model's prediction. "
#             "They do not establish causal effects. The model was "
#             "trained on synthetic labels, which do not establish "
#             "real-world recruiter behavior. Diploma Percentage and "
#             "Has Diploma are retained in the student profile but "
#             "are excluded from model prediction and explanation."
#         ),
#     }

#     return result


# # ============================================================
# # SERVICE STATUS
# # ============================================================

# def get_service_status() -> dict[str, Any]:
#     """
#     Return prediction service readiness information.

#     SHAP readiness is reported separately and is not required
#     for ordinary predictions.
#     """

#     model = get_model()

#     return {
#         "status": "ready",
#         "model_loaded": model is not None,
#         "shap_initialized": _explainer is not None,
#         "model_name": "Logistic Regression",
#         "feature_count": len(EXPECTED_FEATURES),
#         "threshold": THRESHOLD,
#     }
