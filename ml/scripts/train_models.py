"""
Model training and comparison for the
AI-Based Internship Success Predictor.

The dataset contains 22 predictor columns.
Only 18 approved features are used for ML.

Four profile fields are retained in the dataset
but excluded from model training:
Graduation Year, Department,
Diploma Percentage, and Has Diploma.
"""

from pathlib import Path
import argparse
import json
import sys

import joblib
import numpy as np
import pandas as pd

from scipy import sparse

from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    RandomForestClassifier,
    HistGradientBoostingClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    StratifiedKFold,
    cross_validate,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer


# --------------------------------------------------
# 1. PATHS AND CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "ml"
    / "data"
    / "raw"
    / "internship_success_dataset_v9_corrected.csv"
)

REPORT_DIR = PROJECT_ROOT / "ml" / "reports"
ARTIFACT_DIR = PROJECT_ROOT / "ml" / "artifacts"

TARGET_COLUMN = "Internship_Success"

RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 3

# These fields remain in the dataset and student profile.
# They must never enter the predictive model.
EXCLUDED_PROFILE_FEATURES = [
    "Graduation Year",
    "Department",
    "Diploma Percentage",
    "Has Diploma",
]

sys.path.insert(0, str(PROJECT_ROOT / "ml"))

from preprocessing import (
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    EXPECTED_FEATURES,
    build_preprocessor,
)


# --------------------------------------------------
# 2. HELPER FUNCTIONS
# --------------------------------------------------

def sparse_to_dense(matrix):
    """Convert sparse matrices to dense arrays when required."""

    if sparse.issparse(matrix):
        return matrix.toarray()

    return np.asarray(matrix)


def create_pipeline(model, needs_dense=False):
    """Combine preprocessing and a classifier."""

    steps = [
        ("preprocessor", build_preprocessor())
    ]

    if needs_dense:
        steps.append(
            (
                "dense_converter",
                FunctionTransformer(
                    sparse_to_dense,
                    accept_sparse=True,
                ),
            )
        )

    steps.append(("classifier", model))

    return Pipeline(steps)


def validate_feature_schema(df):
    """
    Validate the complete dataset schema and select
    only the approved 18 predictive features.
    """

    if df.columns.duplicated().any():
        duplicates = df.columns[df.columns.duplicated()].tolist()
        raise ValueError(f"Duplicate dataset columns: {duplicates}")

    if TARGET_COLUMN not in df.columns:
        raise ValueError("Target column is missing.")

    expected_model_features = NUMERIC_FEATURES + CATEGORICAL_FEATURES

    if EXPECTED_FEATURES != expected_model_features:
        raise ValueError(
            "EXPECTED_FEATURES order does not match "
            "NUMERIC_FEATURES + CATEGORICAL_FEATURES."
        )

    if len(EXPECTED_FEATURES) != 18:
        raise ValueError(
            f"Expected exactly 18 model features, "
            f"found {len(EXPECTED_FEATURES)}."
        )

    if set(NUMERIC_FEATURES) & set(CATEGORICAL_FEATURES):
        raise ValueError("Numeric and categorical features overlap.")

    expected_dataset_columns = (
        set(EXPECTED_FEATURES)
        | set(EXCLUDED_PROFILE_FEATURES)
        | {TARGET_COLUMN}
    )

    actual_dataset_columns = set(df.columns)

    missing_columns = expected_dataset_columns - actual_dataset_columns
    unexpected_columns = actual_dataset_columns - expected_dataset_columns

    if missing_columns or unexpected_columns:
        raise ValueError(
            "Dataset schema mismatch.\n"
            f"Missing columns: {sorted(missing_columns)}\n"
            f"Unexpected columns: {sorted(unexpected_columns)}"
        )

    # Select only the approved features in canonical order.
    X = df.loc[:, EXPECTED_FEATURES].copy()

    if list(X.columns) != EXPECTED_FEATURES:
        raise ValueError("Model feature order validation failed.")

    if any(
        feature in X.columns
        for feature in EXCLUDED_PROFILE_FEATURES
    ):
        raise ValueError("An excluded diploma field entered model inputs.")

    return X


# --------------------------------------------------
# 3. MAIN TRAINING FUNCTION
# --------------------------------------------------

def main(check_features_only=False):

    print("\n========== MODEL TRAINING ==========\n")

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(
        DATASET_PATH,
        low_memory=False,
        keep_default_na=False,
    )

    print("Dataset shape:", df.shape)

    # Validate and select model features.
    X = validate_feature_schema(df)

    y = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="raise",
    ).astype(int)

    if set(y.unique()) != {0, 1}:
        raise ValueError(
            "Target must contain only binary values 0 and 1."
        )

    print("\n========== FEATURE SCHEMA ==========\n")
    print("Dataset predictor columns:", df.shape[1] - 1)
    print("Selected model features:", X.shape[1])
    print("Numeric features:", len(NUMERIC_FEATURES))
    print("Categorical features:", len(CATEGORICAL_FEATURES))

    print("\nExcluded profile fields:")
    for feature in EXCLUDED_PROFILE_FEATURES:
        print(f"  - {feature}")

    print("\nSelected model feature order:")
    for index, feature in enumerate(X.columns, start=1):
        print(f"{index:02d}. {feature}")

    print("\nTarget distribution:")
    print(y.value_counts().sort_index())

    # Feature-only mode: do not train or overwrite artifacts.
    if check_features_only:
        print("\nFEATURE SCHEMA CHECK PASSED.")
        print("No model was trained.")
        print("No model artifact was overwritten.")
        return

    # --------------------------------------------------
    # 4. TRAIN-TEST SPLIT
    # --------------------------------------------------

    train_indices, test_indices = train_test_split(
        df.index,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    X_train = X.loc[train_indices]
    X_test = X.loc[test_indices]

    y_train = y.loc[train_indices]
    y_test = y.loc[test_indices]

    print("\nTraining rows:", len(X_train))
    print("Testing rows:", len(X_test))

    print("\nTraining target distribution:")
    print(y_train.value_counts().sort_index())

    print("\nTesting target distribution:")
    print(y_test.value_counts().sort_index())

    # Save exact split indices for reproducibility.
    split_data = pd.concat(
        [
            pd.DataFrame({
                "row_index": train_indices,
                "partition": "train",
            }),
            pd.DataFrame({
                "row_index": test_indices,
                "partition": "test",
            }),
        ],
        ignore_index=True,
    )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    split_data.to_csv(
        REPORT_DIR / "train_test_split_indices.csv",
        index=False,
    )

    # --------------------------------------------------
    # 5. DEFINE MODELS
    # --------------------------------------------------

    models = {
        "Dummy Classifier": create_pipeline(
            DummyClassifier(strategy="most_frequent")
        ),

        "Logistic Regression": create_pipeline(
            LogisticRegression(
                C=1.0,
                max_iter=1000,
                random_state=RANDOM_STATE,
            )
        ),

        "Random Forest": create_pipeline(
            RandomForestClassifier(
                n_estimators=200,
                min_samples_leaf=2,
                random_state=RANDOM_STATE,
                n_jobs=-1,
            )
        ),

        "HistGradientBoosting": create_pipeline(
            HistGradientBoostingClassifier(
                max_iter=150,
                learning_rate=0.08,
                max_leaf_nodes=31,
                l2_regularization=1.0,
                random_state=RANDOM_STATE,
            ),
            needs_dense=True,
        ),
    }

    # --------------------------------------------------
    # 6. CROSS-VALIDATION
    # --------------------------------------------------

    print("\n========== CROSS-VALIDATION ==========\n")

    cv = StratifiedKFold(
        n_splits=CV_FOLDS,
        shuffle=True,
        random_state=RANDOM_STATE,
    )

    scoring = {
        "accuracy": "accuracy",
        "balanced_accuracy": "balanced_accuracy",
        "macro_f1": "f1_macro",
        "roc_auc": "roc_auc",
    }

    cv_results = []

    for model_name, pipeline in models.items():

        print(f"\nEvaluating: {model_name}")

        scores = cross_validate(
            pipeline,
            X_train,
            y_train,
            cv=cv,
            scoring=scoring,
            n_jobs=1,
            error_score="raise",
        )

        result = {
            "model": model_name,
        }

        for metric in scoring:

            values = scores[f"test_{metric}"]

            result[f"{metric}_mean"] = float(
                np.mean(values)
            )

            result[f"{metric}_std"] = float(
                np.std(values, ddof=1)
            )

        result["mean_fit_time"] = float(
            np.mean(scores["fit_time"])
        )

        cv_results.append(result)

        print(
            f"ROC-AUC: {result['roc_auc_mean']:.4f} "
            f"+/- {result['roc_auc_std']:.4f}"
        )

    cv_df = pd.DataFrame(cv_results)

    cv_df.to_csv(
        REPORT_DIR / "model_comparison_cv.csv",
        index=False,
    )

    print("\n========== CV COMPARISON ==========\n")

    print(
        cv_df[
            [
                "model",
                "accuracy_mean",
                "balanced_accuracy_mean",
                "macro_f1_mean",
                "roc_auc_mean",
            ]
        ].to_string(index=False)
    )

    # --------------------------------------------------
    # 7. SELECT BEST NON-BASELINE MODEL
    # --------------------------------------------------

    eligible_models = cv_df[
        cv_df["model"] != "Dummy Classifier"
    ]

    best_model_name = (
        eligible_models
        .sort_values(
            "roc_auc_mean",
            ascending=False,
        )
        .iloc[0]["model"]
    )

    print("\nSelected model:", best_model_name)

    # Selection uses training CV results only.
    best_pipeline = clone(models[best_model_name])

    # --------------------------------------------------
    # 8. FINAL MODEL FIT
    # --------------------------------------------------

    print("\n========== FINAL MODEL FIT ==========\n")

    best_pipeline.fit(X_train, y_train)

    print("Model fitted on:", len(X_train), "records")

    # --------------------------------------------------
    # 9. HELD-OUT TEST EVALUATION
    # --------------------------------------------------

    print("\n========== HELD-OUT TEST EVALUATION ==========\n")

    predictions = best_pipeline.predict(X_test)
    probabilities = best_pipeline.predict_proba(X_test)[:, 1]

    if not np.isfinite(probabilities).all():
        raise ValueError("Model produced non-finite probabilities.")

    metrics = {
        "selected_model": best_model_name,
        "selection_metric": "3-fold mean ROC-AUC",
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "training_rows": len(X_train),
        "testing_rows": len(X_test),
        "threshold": 0.5,

        "accuracy": float(
            accuracy_score(y_test, predictions)
        ),

        "balanced_accuracy": float(
            balanced_accuracy_score(y_test, predictions)
        ),

        "precision_success": float(
            precision_score(
                y_test,
                predictions,
                zero_division=0,
            )
        ),

        "recall_success": float(
            recall_score(
                y_test,
                predictions,
                zero_division=0,
            )
        ),

        "macro_f1": float(
            f1_score(
                y_test,
                predictions,
                average="macro",
            )
        ),

        "roc_auc": float(
            roc_auc_score(y_test, probabilities)
        ),

        "confusion_matrix_labels_0_1": (
            confusion_matrix(
                y_test,
                predictions,
                labels=[0, 1],
            ).tolist()
        ),

        "classification_report": classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=[
                "Not Successful",
                "Successful",
            ],
            output_dict=True,
            zero_division=0,
        ),

        "validation_warning": (
            "Synthetic labels: these metrics measure "
            "performance against simulated outcomes, "
            "not real-world internship outcomes."
        ),
    }

    print("Accuracy:", round(metrics["accuracy"], 4))
    print(
        "Balanced accuracy:",
        round(metrics["balanced_accuracy"], 4),
    )
    print(
        "Precision:",
        round(metrics["precision_success"], 4),
    )
    print(
        "Recall:",
        round(metrics["recall_success"], 4),
    )
    print("Macro F1:", round(metrics["macro_f1"], 4))
    print("ROC-AUC:", round(metrics["roc_auc"], 4))

    print("\nConfusion matrix:")
    print(
        np.array(
            metrics["confusion_matrix_labels_0_1"]
        )
    )

    print("\nClassification report:")
    print(
        classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=[
                "Not Successful",
                "Successful",
            ],
            zero_division=0,
        )
    )

    # --------------------------------------------------
    # 10. SAVE RESULTS AND MODEL
    # --------------------------------------------------

    cv_comparison = cv_df.to_dict(orient="records")

    complete_report = {
        "experiment": "v9 internship success model comparison",
        "dataset": DATASET_PATH.name,
        "dataset_rows": len(df),
        "dataset_predictor_count": df.shape[1] - 1,
        "predictor_count": len(EXPECTED_FEATURES),
        "model_features": EXPECTED_FEATURES,
        "excluded_profile_features": EXCLUDED_PROFILE_FEATURES,
        "numeric_feature_count": len(NUMERIC_FEATURES),
        "categorical_feature_count": len(CATEGORICAL_FEATURES),

        "cross_validation": {
            "folds": CV_FOLDS,
            "scoring": list(scoring.keys()),
            "results": cv_comparison,
        },

        "selected_model": best_model_name,
        "test_metrics": metrics,
    }

    report_path = REPORT_DIR / "model_training_report.json"

    report_path.write_text(
        json.dumps(complete_report, indent=4),
        encoding="utf-8",
    )

    model_path = ARTIFACT_DIR / "selected_model.joblib"

    joblib.dump(
        best_pipeline,
        model_path,
    )

    print("\n========== EXPERIMENT COMPLETED ==========\n")
    print("Selected model:", best_model_name)
    print("Model features:", len(EXPECTED_FEATURES))
    print("Model saved:", model_path)
    print("CV report saved:", REPORT_DIR / "model_comparison_cv.csv")
    print("Test report saved:", report_path)
    print("Split indices saved:", REPORT_DIR / "train_test_split_indices.csv")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--check-features",
        action="store_true",
        help="Validate the 18-feature schema without training.",
    )

    args = parser.parse_args()

    main(check_features_only=args.check_features)
