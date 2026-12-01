
"""
Feature explainability for the selected internship prediction model.

Methods:
1. Logistic Regression coefficients
2. Permutation feature importance

The held-out test set is used for descriptive explainability only.
It must not be used to tune or select the model.

The dataset retains 22 predictor fields, but the model uses
only the 18 features defined in ml/preprocessing.py.

Graduation Year, Department, Diploma Percentage and Has Diploma
are excluded from model training, prediction and explainability.
"""

from pathlib import Path
import json
import sys

import joblib
import numpy as np
import pandas as pd

from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Make shared preprocessing configuration importable.
sys.path.insert(0, str(PROJECT_ROOT / "ml"))

from preprocessing import (
    TARGET_COLUMN,
    EXPECTED_FEATURES,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
)


DATASET_PATH = (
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

REPORT_DIR = PROJECT_ROOT / "ml" / "reports"

TARGET = TARGET_COLUMN

EXCLUDED_PROFILE_FEATURES = [
    "Graduation Year",
    "Department",
    "Diploma Percentage",
    "Has Diploma",
]

RANDOM_STATE = 42
TEST_SIZE = 0.20
PERMUTATION_REPEATS = 5


# --------------------------------------------------
# 2. VALIDATION HELPERS
# --------------------------------------------------

def validate_feature_configuration():
    """Validate the shared 18-feature configuration."""

    if len(EXPECTED_FEATURES) != 18:
        raise ValueError(
            f"Expected 18 model features, found {len(EXPECTED_FEATURES)}."
        )

    if EXPECTED_FEATURES != NUMERIC_FEATURES + CATEGORICAL_FEATURES:
        raise ValueError(
            "EXPECTED_FEATURES ordering does not match "
            "the shared preprocessing configuration."
        )

    if set(EXPECTED_FEATURES) & set(EXCLUDED_PROFILE_FEATURES):
        raise ValueError(
            "An excluded profile field appears in model features."
        )


def validate_model_schema(model):
    """Verify that the saved model expects exactly 18 features."""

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
            "the current 18-feature configuration.\n"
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

    return preprocessor, classifier

# --------------------------------------------------
# 3. MAIN
# --------------------------------------------------

def main():

    print("\n========== FEATURE EXPLAINABILITY ==========\n")

    validate_feature_configuration()

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    if not MODEL_PATH.exists():
        raise FileNotFoundError(MODEL_PATH)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------
    # LOAD DATASET
    # --------------------------------------------------

    df = pd.read_csv(
        DATASET_PATH,
        low_memory=False,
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

    # Select exactly the 18 model features.
    X = df.loc[:, EXPECTED_FEATURES].copy()

    y = pd.to_numeric(
        df[TARGET],
        errors="raise",
    ).astype(int)

    if set(y.unique()) != {0, 1}:
        raise ValueError(
            "Target must contain only binary values 0 and 1."
        )

    model = joblib.load(MODEL_PATH)

    preprocessor, classifier = validate_model_schema(model)

    print("Dataset shape:", df.shape)
    print("Dataset predictor columns:", df.shape[1] - 1)
    print("Model input features:", X.shape[1])
    print("Excluded profile fields:", EXCLUDED_PROFILE_FEATURES)
    print("Model:", MODEL_PATH.name)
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

    print("Training rows:", len(X_train))
    print("Testing rows:", len(X_test))

    # --------------------------------------------------
    # 4. LOGISTIC REGRESSION COEFFICIENTS
    # --------------------------------------------------


    print("\n========== MODEL COEFFICIENTS ==========\n")

    feature_names = preprocessor.get_feature_names_out()

    if hasattr(classifier, "coef_"):

        coefficients = classifier.coef_[0]

        if len(feature_names) != len(coefficients):
            raise ValueError(
                "Feature-name and coefficient dimensions do not match."
            )

        coefficient_df = pd.DataFrame({
            "encoded_feature": feature_names,
            "coefficient": coefficients,
            "odds_ratio": np.exp(
                np.clip(coefficients, -50, 50)
            ),
        })

        coefficient_df["direction"] = np.where(
            coefficient_df["coefficient"] > 0,
            "Positive",
            "Negative",
        )

        coefficient_df["absolute_coefficient"] = (
            coefficient_df["coefficient"].abs()
        )

        coefficient_df = coefficient_df.sort_values(
            "absolute_coefficient",
            ascending=False,
        ).reset_index(drop=True)

        for excluded_feature in EXCLUDED_PROFILE_FEATURES:
            if any(
                name == excluded_feature
                or name.startswith(excluded_feature + "_")
                for name in coefficient_df["encoded_feature"]
            ):
                raise ValueError(
                    f"Excluded feature found in coefficients: {excluded_feature}"
                )

        coefficient_path = (
            REPORT_DIR / "logistic_regression_coefficients.csv"
        )

        coefficient_df.to_csv(
            coefficient_path,
            index=False,
        )

        print("Encoded coefficient count:", len(coefficient_df))
        print("\nTop 15 encoded coefficients:")

        print(
            coefficient_df[
                [
                    "encoded_feature",
                    "coefficient",
                    "odds_ratio",
                    "direction",
                ]
            ].head(15).to_string(index=False)
        )

    else:
        coefficient_df = None
        coefficient_path = None

        print(
            "Coefficient analysis skipped: "
            "selected model does not expose linear coefficients."
        )

    # --------------------------------------------------
    # 5. PERMUTATION FEATURE IMPORTANCE
    # --------------------------------------------------

    print("\n========== PERMUTATION IMPORTANCE ==========\n")

    print(
        "Calculating permutation importance on held-out test data..."
    )

    result = permutation_importance(
        model,
        X_test,
        y_test,
        scoring="roc_auc",
        n_repeats=PERMUTATION_REPEATS,
        random_state=RANDOM_STATE,
        n_jobs=1,
    )

    if len(result.importances_mean) != len(EXPECTED_FEATURES):
        raise ValueError(
            "Permutation importance count does not match "
            "the 18 original model features."
        )

    importance_df = pd.DataFrame({
        "feature": EXPECTED_FEATURES,
        "importance_mean": result.importances_mean,
        "importance_std": result.importances_std,
    })

    importance_df = importance_df.sort_values(
        "importance_mean",
        ascending=False,
    ).reset_index(drop=True)

    importance_df["rank"] = (
        np.arange(1, len(importance_df) + 1)
    )

    if set(importance_df["feature"]) & set(EXCLUDED_PROFILE_FEATURES):
        raise ValueError(
            "Excluded profile fields found in permutation importance."
        )

    importance_path = (
        REPORT_DIR / "permutation_feature_importance.csv"
    )

    importance_df.to_csv(
        importance_path,
        index=False,
    )

    print("\nFeature importance ranking:")

    print(
        importance_df[
            [
                "rank",
                "feature",
                "importance_mean",
                "importance_std",
            ]
        ].to_string(index=False)
    )

    # --------------------------------------------------
    # 6. MODEL PERFORMANCE REFERENCE
    # --------------------------------------------------

    probabilities = model.predict_proba(X_test)[:, 1]

    if not np.isfinite(probabilities).all():
        raise ValueError(
            "Model generated non-finite probabilities."
        )

    baseline_auc = roc_auc_score(
        y_test,
        probabilities,
    )

    print(
        "\nReference test ROC-AUC:",
        round(baseline_auc, 5),
    )

    # --------------------------------------------------
    # 7. SAVE SUMMARY
    # --------------------------------------------------

    summary = {
        "model": type(classifier).__name__,
        "dataset": DATASET_PATH.name,
        "test_rows": len(X_test),
        "test_roc_auc": float(baseline_auc),
        "permutation_repeats": PERMUTATION_REPEATS,
        "dataset_predictor_count": df.shape[1] - 1,
        "model_feature_count": len(EXPECTED_FEATURES),
        "encoded_feature_count": len(feature_names),
        "numeric_feature_count": len(NUMERIC_FEATURES),
        "categorical_feature_count": len(CATEGORICAL_FEATURES),
        "excluded_profile_features": EXCLUDED_PROFILE_FEATURES,
        "model_features": EXPECTED_FEATURES,
        # "coefficient_feature_count": len(feature_names),
        "permutation_feature_count": len(importance_df),
        "interpretation_warning": (
            "Coefficients and permutation importance describe "
            "model associations, not causal effects. Labels are synthetic. "
            "Encoded categorical coefficients are category-specific. "
            "Graduation Year, Department, Diploma Percentage and Has Diploma "
            "are excluded from the predictive model."
        ),
        # "coefficient_report": str(coefficient_path),
        "coefficient_feature_count": (
            len(coefficient_df) if coefficient_df is not None else None
        ),
        "coefficient_report": (
            str(coefficient_path) if coefficient_path is not None else None
        ),
        "permutation_report": str(importance_path),
    }

    summary_path = (
        REPORT_DIR / "explainability_summary.json"
    )

    summary_path.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8",
    )

    print("\n========== EXPLAINABILITY COMPLETED ==========\n")

    print("Model features:", len(EXPECTED_FEATURES))
    print("Encoded features:", len(feature_names))
    print("Permutation features:", len(importance_df))
    print("Coefficient report:", coefficient_path)
    print("Permutation report:", importance_path)
    print("Summary report:", summary_path)


if __name__ == "__main__":
    main()
