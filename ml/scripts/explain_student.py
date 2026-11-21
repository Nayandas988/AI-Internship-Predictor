
"""
Generate individual student SHAP explanations.

Predictive model:
    20 approved features.

Student profile:
    22 fields, including two non-predictive diploma fields.

The two diploma fields are retained in the profile report,
but are excluded from model predictions and SHAP contributions.

Methods:
    - SHAP LinearExplainer
    - Original-feature SHAP aggregation
    - SHAP reconstruction verification
    - Individual waterfall plots

The held-out test set is used for descriptive explanation only.
It must not be used for model selection or tuning.
"""

import argparse
import json
import sys

from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from sklearn.model_selection import train_test_split


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Import shared feature configuration.
sys.path.insert(0, str(PROJECT_ROOT / "ml"))

from preprocessing import (
    TARGET_COLUMN,
    EXPECTED_FEATURES,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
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

OUTPUT_DIR = (
    PROJECT_ROOT
    / "ml"
    / "reports"
    / "shap_explanations"
)

TARGET = TARGET_COLUMN

EXCLUDED_PROFILE_FEATURES = [
    "Diploma Percentage",
    "Has Diploma",
]

THRESHOLD = 0.50
BACKGROUND_SIZE = 1000
RANDOM_STATE = 42
TEST_SIZE = 0.20


# --------------------------------------------------
# 2. VALIDATION HELPERS
# --------------------------------------------------

def validate_feature_configuration():
    """Verify the shared 20-feature configuration."""

    if len(EXPECTED_FEATURES) != 20:
        raise ValueError(
            f"Expected 20 model features, found {len(EXPECTED_FEATURES)}."
        )

    if EXPECTED_FEATURES != NUMERIC_FEATURES + CATEGORICAL_FEATURES:
        raise ValueError(
            "EXPECTED_FEATURES does not match the shared "
            "numeric and categorical feature ordering."
        )

    if set(EXPECTED_FEATURES) & set(EXCLUDED_PROFILE_FEATURES):
        raise ValueError(
            "An excluded diploma field appears in model features."
        )


def validate_model_schema(model):
    """Verify that the saved model expects exactly 20 features."""

    if not hasattr(model, "named_steps"):
        raise TypeError(
            "Expected a fitted scikit-learn Pipeline."
        )

    if (
        "preprocessor" not in model.named_steps
        or "classifier" not in model.named_steps
    ):
        raise ValueError(
            "Model must contain preprocessor and classifier steps."
        )

    preprocessor = model.named_steps["preprocessor"]
    classifier = model.named_steps["classifier"]

    if not hasattr(preprocessor, "feature_names_in_"):
        raise ValueError(
            "Fitted preprocessor does not expose input feature names."
        )

    saved_features = list(preprocessor.feature_names_in_)

    if saved_features != EXPECTED_FEATURES:
        raise ValueError(
            "Saved model feature schema does not match "
            "the expected 20-feature configuration.\n"
            f"Saved: {saved_features}\n"
            f"Expected: {EXPECTED_FEATURES}"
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

    if not hasattr(classifier, "decision_function"):
        raise ValueError(
            "Classifier must support decision_function for SHAP verification."
        )

    return preprocessor, classifier


def json_safe(value):
    """Convert NumPy and Pandas values into JSON-safe values."""

    if isinstance(value, np.generic):
        value = value.item()

    if pd.isna(value):
        return None

    return value


# --------------------------------------------------
# 3. SHAP FEATURE MAPPING
# --------------------------------------------------

def map_encoded_features_to_original(
    encoded_names,
    original_names,
):
    """
    Map each encoded feature to its original input column.

    Handles numeric and one-hot encoded categorical features.
    Uses the longest matching original feature name.
    """

    mapping = []

    sorted_original_names = sorted(
        original_names,
        key=len,
        reverse=True,
    )

    for encoded_name in encoded_names:

        matched_name = None

        for original_name in sorted_original_names:

            if (
                encoded_name == original_name
                or encoded_name.startswith(original_name + "_")
            ):
                matched_name = original_name
                break

        if matched_name is None:
            raise ValueError(
                f"Could not map encoded feature: {encoded_name}"
            )

        mapping.append(matched_name)

    return mapping


def aggregate_shap_by_original_feature(
    shap_values,
    encoded_names,
    original_names,
):
    """
    Sum encoded SHAP contributions belonging to the same
    original predictive feature.

    The sum preserves total SHAP contribution.
    """

    values = np.asarray(shap_values, dtype=float)

    if values.ndim != 1:
        raise ValueError(
            "SHAP values must be a one-dimensional array for one student."
        )

    if len(values) != len(encoded_names):
        raise ValueError(
            "SHAP values and encoded feature names have different lengths."
        )

    if not np.isfinite(values).all():
        raise ValueError(
            "SHAP values contain non-finite numbers."
        )

    feature_mapping = map_encoded_features_to_original(
        encoded_names,
        original_names,
    )

    contributions = {
        feature: 0.0
        for feature in original_names
    }

    for original_name, value in zip(feature_mapping, values):
        contributions[original_name] += float(value)

    result = pd.DataFrame([
        {
            "feature": feature,
            "shap_contribution": contribution,
        }
        for feature, contribution in contributions.items()
    ])

    result["absolute_contribution"] = (
        result["shap_contribution"].abs()
    )

    return result.sort_values(
        "absolute_contribution",
        ascending=False,
    ).reset_index(drop=True)


# --------------------------------------------------
# 4. MAIN STUDENT EXPLANATION FUNCTION
# --------------------------------------------------

def explain_student(
    row_index,
    X,
    X_profile,
    y,
    model,
    explainer,
    encoded_feature_names,
    output_dir,
):
    """Generate an individual student's SHAP explanation."""

    print("\n" + "=" * 60)
    print(f"EXPLAINING STUDENT ROW: {row_index}")
    print("=" * 60)

    # Retrieve exactly 20 predictive features.
    student = X.loc[[row_index]]

    # Retrieve all 22 profile fields separately.
    student_profile = X_profile.loc[row_index]

    actual_label = int(y.loc[row_index])

    preprocessor = model.named_steps["preprocessor"]
    classifier = model.named_steps["classifier"]

    # Transform the 20 predictive features.
    transformed_student = preprocessor.transform(student)

    # Generate prediction.
    probability = float(
        model.predict_proba(student)[0, 1]
    )

    predicted_class = int(
        probability >= THRESHOLD
    )

    # Generate SHAP values.
    shap_result = explainer(transformed_student)

    student_shap_values = np.asarray(
        shap_result.values,
        dtype=float,
    )[0]

    base_values = np.asarray(
        shap_result.base_values,
        dtype=float,
    ).reshape(-1)

    if base_values.size != 1:
        raise ValueError(
            "Expected exactly one SHAP base value."
        )

    base_value = float(base_values[0])

    # --------------------------------------------------
    # SHAP RECONSTRUCTION CHECK
    # --------------------------------------------------

    decision_score = float(
        classifier.decision_function(transformed_student)[0]
    )

    reconstructed_score = (
        base_value + float(student_shap_values.sum())
    )

    reconstruction_error = abs(
        decision_score - reconstructed_score
    )

    if not np.isfinite(reconstruction_error):
        raise ValueError(
            "SHAP reconstruction error is non-finite."
        )

    if reconstruction_error > 1e-5:
        raise AssertionError(
            f"SHAP reconstruction failed for row {row_index}. "
            f"Error: {reconstruction_error}"
        )

    # --------------------------------------------------
    # AGGREGATE TO 20 ORIGINAL FEATURES
    # --------------------------------------------------

    original_contributions = aggregate_shap_by_original_feature(
        student_shap_values,
        encoded_feature_names,
        EXPECTED_FEATURES,
    )

    if len(original_contributions) != 20:
        raise ValueError(
            "Expected exactly 20 original-feature contributions."
        )

    if set(original_contributions["feature"]) != set(EXPECTED_FEATURES):
        raise ValueError(
            "SHAP contributions do not match the expected model features."
        )

    positive_contributions = (
        original_contributions[
            original_contributions["shap_contribution"] > 0
        ]
        .sort_values(
            "shap_contribution",
            ascending=False,
        )
        .head(5)
    )

    negative_contributions = (
        original_contributions[
            original_contributions["shap_contribution"] < 0
        ]
        .sort_values(
            "shap_contribution",
            ascending=True,
        )
        .head(5)
    )

    # --------------------------------------------------
    # DISPLAY RESULTS
    # --------------------------------------------------

    print(f"Actual synthetic label: {actual_label}")
    print(f"Predicted class:        {predicted_class}")
    print(f"Predicted probability:  {probability:.4f}")
    print(f"Base value (log-odds):  {base_value:.6f}")
    print(f"Decision score:         {decision_score:.6f}")
    print(f"Reconstruction error:   {reconstruction_error:.2e}")

    print("\nPredictive features explained:", len(original_contributions))
    print("Excluded diploma fields:", EXCLUDED_PROFILE_FEATURES)

    print("\nTop positive contributions:")

    if positive_contributions.empty:
        print("No positive contributions.")
    else:
        print(
            positive_contributions[
                ["feature", "shap_contribution"]
            ].to_string(index=False)
        )

    print("\nTop negative contributions:")

    if negative_contributions.empty:
        print("No negative contributions.")
    else:
        print(
            negative_contributions[
                ["feature", "shap_contribution"]
            ].to_string(index=False)
        )

    # --------------------------------------------------
    # SAVE JSON REPORT
    # --------------------------------------------------

    predictive_student_values = {
        str(column): json_safe(student.iloc[0][column])
        for column in EXPECTED_FEATURES
    }

    non_predictive_profile_values = {
        feature: json_safe(student_profile[feature])
        for feature in EXCLUDED_PROFILE_FEATURES
    }

    report = {
        "student_row_index": int(row_index),
        "actual_synthetic_label": actual_label,
        "predicted_class": predicted_class,
        "predicted_success_probability": probability,
        "classification_threshold": THRESHOLD,
        "base_value_log_odds": base_value,
        "model_decision_score_log_odds": decision_score,
        "shap_reconstruction_error": reconstruction_error,

        "model_feature_count": len(EXPECTED_FEATURES),
        "encoded_feature_count": len(encoded_feature_names),

        "original_student_features": predictive_student_values,

        "non_predictive_profile_fields": (
            non_predictive_profile_values
        ),

        "excluded_profile_features": EXCLUDED_PROFILE_FEATURES,

        "positive_contributions": [
            {
                "feature": row["feature"],
                "contribution": float(row["shap_contribution"]),
            }
            for _, row in positive_contributions.iterrows()
        ],

        "negative_contributions": [
            {
                "feature": row["feature"],
                "contribution": float(row["shap_contribution"]),
            }
            for _, row in negative_contributions.iterrows()
        ],

        "all_original_feature_contributions": [
            {
                "feature": row["feature"],
                "contribution": float(row["shap_contribution"]),
            }
            for _, row in original_contributions.iterrows()
        ],

        "interpretation_note": (
            "SHAP contributions explain this model's prediction. "
            "They do not establish causal effects. The target labels "
            "come from a synthetic dataset and do not establish "
            "real-world recruiter behavior. Diploma Percentage and "
            "Has Diploma are retained as profile information but "
            "are excluded from prediction and SHAP explanations."
        ),
    }

    json_path = (
        output_dir / f"student_{row_index}_explanation.json"
    )

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    # --------------------------------------------------
    # GENERATE WATERFALL PLOT
    # --------------------------------------------------

    transformed_values = transformed_student

    if hasattr(transformed_values, "toarray"):
        transformed_values = transformed_values.toarray()

    transformed_values = np.asarray(
        transformed_values,
        dtype=float,
    ).reshape(-1)

    if len(transformed_values) != len(encoded_feature_names):
        raise ValueError(
            "Waterfall data does not match encoded feature names."
        )

    explanation = shap.Explanation(
        values=student_shap_values,
        base_values=base_value,
        data=transformed_values,
        feature_names=encoded_feature_names,
    )

    # plt.figure(figsize=(12, 8))
    plt.figure(figsize=(16, 10))

    shap.plots.waterfall(
        explanation,
        max_display=15,
        show=False,
    )

    plt.title(
        f"SHAP Waterfall - Student Row {row_index}",
        pad=20,
    )

    # plt.tight_layout()
    plt.subplots_adjust(
        left=0.45,
        right=0.98,
        top=0.92,
        bottom=0.08,
    )

    plot_path = (
        output_dir / f"student_{row_index}_waterfall.png"
    )

    plt.savefig(
        plot_path,
        dpi=150,
        bbox_inches="tight",
    )

    plt.close()

    print("\nSaved files:")
    print("JSON:", json_path)
    print("Plot:", plot_path)

    return report


# --------------------------------------------------
# 5. MAIN
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Generate individual student SHAP explanations."
    )

    parser.add_argument(
        "--row-index",
        type=int,
        default=None,
        help="Explain a specific original dataset row from the test set.",
    )

    args = parser.parse_args()

    print("\n========== INDIVIDUAL STUDENT EXPLAINABILITY ==========\n")

    validate_feature_configuration()

    if not DATA_PATH.exists():
        raise FileNotFoundError(DATA_PATH)

    if not MODEL_PATH.exists():
        raise FileNotFoundError(MODEL_PATH)

    # --------------------------------------------------
    # LOAD DATASET
    # --------------------------------------------------

    df = pd.read_csv(
        DATA_PATH,
        keep_default_na=False,
    )

    if TARGET not in df.columns:
        raise ValueError(
            f"Dataset target column is missing: {TARGET}"
        )

    expected_dataset_columns = (
        set(EXPECTED_FEATURES)
        | set(EXCLUDED_PROFILE_FEATURES)
        | {TARGET}
    )

    if set(df.columns) != expected_dataset_columns:
        raise ValueError(
            "Dataset schema mismatch.\n"
            f"Missing: {sorted(expected_dataset_columns - set(df.columns))}\n"
            f"Unexpected: {sorted(set(df.columns) - expected_dataset_columns)}"
        )

    # Keep the full profile separate from model inputs.
    X_profile = df.drop(columns=[TARGET]).copy()

    # Only 20 features enter the model and SHAP.
    X = X_profile.loc[:, EXPECTED_FEATURES].copy()

    y = pd.to_numeric(
        df[TARGET],
        errors="raise",
    ).astype(int)

    if set(y.unique()) != {0, 1}:
        raise ValueError(
            "Target must contain only binary values 0 and 1."
        )

    # --------------------------------------------------
    # LOAD AND VERIFY MODEL
    # --------------------------------------------------

    model = joblib.load(MODEL_PATH)

    preprocessor, classifier = validate_model_schema(model)

    encoded_feature_names = (
        preprocessor.get_feature_names_out().tolist()
    )

    if len(encoded_feature_names) != len(set(encoded_feature_names)):
        raise ValueError(
            "Duplicate encoded feature names detected."
        )

    print("Dataset shape:", df.shape)
    print("Dataset predictor columns:", df.shape[1] - 1)
    print("Student profile fields:", X_profile.shape[1])
    print("Model input features:", X.shape[1])
    print("Excluded profile fields:", EXCLUDED_PROFILE_FEATURES)
    print("Classifier:", type(classifier).__name__)

    # --------------------------------------------------
    # REPRODUCE ORIGINAL TRAIN/TEST SPLIT
    # --------------------------------------------------

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    print("\nTraining rows:", len(X_train))
    print("Testing rows:", len(X_test))

    # --------------------------------------------------
    # CREATE SHAP BACKGROUND
    # --------------------------------------------------

    X_train_transformed = preprocessor.transform(X_train)

    print(
        "Training background shape:",
        X_train_transformed.shape,
    )

    print(
        "Encoded features:",
        len(encoded_feature_names),
    )

    background_size = min(
        BACKGROUND_SIZE,
        X_train_transformed.shape[0],
    )

    background = X_train_transformed[:background_size]

    print("SHAP background rows:", background_size)
    print("\nCreating SHAP explainer...")

    explainer = shap.LinearExplainer(
        classifier,
        background,
    )

    # --------------------------------------------------
    # OUTPUT DIRECTORY
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # --------------------------------------------------
    # SELECT STUDENT ROWS
    # --------------------------------------------------

    if args.row_index is not None:

        if args.row_index not in X_test.index:
            raise ValueError(
                "The supplied row index is not part of the "
                "held-out test set. Choose a test-set row."
            )

        selected_indices = [args.row_index]

    else:

        # Select one positive and one negative example
        # from the held-out test set.

        positive_indices = X_test.index[
            y_test == 1
        ]

        negative_indices = X_test.index[
            y_test == 0
        ]

        if len(positive_indices) == 0 or len(negative_indices) == 0:
            raise ValueError(
                "Could not find both target classes in the test set."
            )

        selected_indices = [
            int(positive_indices[0]),
            int(negative_indices[0]),
        ]

    print("\nSelected dataset row indices:", selected_indices)

    # --------------------------------------------------
    # GENERATE EXPLANATIONS
    # --------------------------------------------------

    for row_index in selected_indices:

        explain_student(
            row_index=row_index,
            X=X,
            X_profile=X_profile,
            y=y,
            model=model,
            explainer=explainer,
            encoded_feature_names=encoded_feature_names,
            output_dir=OUTPUT_DIR,
        )

    print("\n" + "=" * 60)
    print("INDIVIDUAL SHAP EXPLANATIONS COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
