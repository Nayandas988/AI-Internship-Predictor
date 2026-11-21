
"""
Probability calibration and threshold analysis.

Uses:
- Existing v9 dataset
- Existing preprocessing pipeline
- Logistic Regression (C=1.0)
- Same stratified 80/20 split (random_state=42)

Thresholds are selected using out-of-fold training predictions.
The held-out test set is used only for final evaluation.
"""

from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
import joblib

from sklearn.calibration import (
    CalibratedClassifierCV,
    calibration_curve,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    brier_score_loss,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_predict,
    train_test_split,
)
from sklearn.pipeline import Pipeline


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

sys.path.insert(0, str(PROJECT_ROOT / "ml"))

from preprocessing import build_preprocessor


# --------------------------------------------------
# 2. BUILD BASE MODEL
# --------------------------------------------------

def build_base_model():

    return Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            (
                "classifier",
                LogisticRegression(
                    C=1.0,
                    max_iter=1000,
                    random_state=RANDOM_STATE,
                ),
            ),
        ]
    )


# --------------------------------------------------
# 3. EVALUATION HELPERS
# --------------------------------------------------

def calculate_probability_metrics(y_true, probabilities):

    probabilities = np.clip(
        np.asarray(probabilities),
        1e-15,
        1 - 1e-15,
    )

    return {
        "roc_auc": float(
            roc_auc_score(y_true, probabilities)
        ),
        "brier_score": float(
            brier_score_loss(y_true, probabilities)
        ),
        "log_loss": float(
            log_loss(y_true, probabilities, labels=[0, 1])
        ),
    }


def calculate_classification_metrics(
    y_true,
    probabilities,
    threshold,
):

    predictions = (
        np.asarray(probabilities) >= threshold
    ).astype(int)

    return {
        "threshold": float(threshold),
        "accuracy": float(
            accuracy_score(y_true, predictions)
        ),
        "balanced_accuracy": float(
            balanced_accuracy_score(y_true, predictions)
        ),
        "precision_success": float(
            precision_score(
                y_true,
                predictions,
                zero_division=0,
            )
        ),
        "recall_success": float(
            recall_score(
                y_true,
                predictions,
                zero_division=0,
            )
        ),
        "macro_f1": float(
            f1_score(
                y_true,
                predictions,
                average="macro",
            )
        ),
        "f1_success": float(
            f1_score(
                y_true,
                predictions,
                zero_division=0,
            )
        ),
    }


def select_threshold(y_true, probabilities, metric):

    """
    Select threshold using out-of-fold training predictions only.

    Ties are resolved in favor of the threshold closest to 0.50.
    """

    thresholds = np.arange(0.05, 0.951, 0.01)

    results = []

    for threshold in thresholds:

        predictions = (
            np.asarray(probabilities) >= threshold
        ).astype(int)

        if metric == "balanced_accuracy":
            score = balanced_accuracy_score(
                y_true,
                predictions,
            )

        elif metric == "f1":
            score = f1_score(
                y_true,
                predictions,
                zero_division=0,
            )

        else:
            raise ValueError(
                f"Unsupported threshold metric: {metric}"
            )

        results.append({
            "threshold": float(threshold),
            "score": float(score),
        })

    best = max(
        results,
        key=lambda item: (
            item["score"],
            -abs(item["threshold"] - 0.50),
        ),
    )

    return best, results


def save_calibration_bins(y_true, probabilities, path):

    """
    Save quantile-based reliability bins.
    """

    frame = pd.DataFrame({
        "actual": np.asarray(y_true),
        "probability": np.asarray(probabilities),
    })

    frame["bin"] = pd.qcut(
        frame["probability"],
        q=10,
        duplicates="drop",
    )

    report = (
        frame.groupby("bin", observed=True)
        .agg(
            samples=("actual", "size"),
            mean_predicted_probability=("probability", "mean"),
            observed_success_rate=("actual", "mean"),
        )
        .reset_index()
    )

    report["bin"] = report["bin"].astype(str)

    report.to_csv(path, index=False)


# --------------------------------------------------
# 4. MAIN EXPERIMENT
# --------------------------------------------------

def main():

    print("\n========== CALIBRATION ANALYSIS ==========\n")

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    df = pd.read_csv(
        DATASET_PATH,
        low_memory=False,
        keep_default_na=False,
    )

    X = df.drop(columns=[TARGET_COLUMN])
    y = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="raise",
    ).astype(int)

    if set(y.unique()) != {0, 1}:
        raise ValueError("Target must contain only 0 and 1.")

    # Reproduce the existing training experiment split.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    print("Training rows:", len(X_train))
    print("Testing rows:", len(X_test))

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    outer_cv = StratifiedKFold(
        n_splits=CV_FOLDS,
        shuffle=True,
        random_state=RANDOM_STATE,
    )

    inner_cv = StratifiedKFold(
        n_splits=CV_FOLDS,
        shuffle=True,
        random_state=RANDOM_STATE + 1,
    )

    base_model = build_base_model()

    calibrated_template = CalibratedClassifierCV(
        estimator=base_model,
        method="sigmoid",
        cv=inner_cv,
        ensemble=True,
    )

    # --------------------------------------------------
    # 5. GENERATE OUT-OF-FOLD PROBABILITIES
    # --------------------------------------------------

    print("\nGenerating raw out-of-fold probabilities...")

    raw_oof = cross_val_predict(
        base_model,
        X_train,
        y_train,
        cv=outer_cv,
        method="predict_proba",
        n_jobs=1,
    )[:, 1]

    print("Generating calibrated out-of-fold probabilities...")

    calibrated_oof = cross_val_predict(
        calibrated_template,
        X_train,
        y_train,
        cv=outer_cv,
        method="predict_proba",
        n_jobs=1,
    )[:, 1]

    # --------------------------------------------------
    # 6. COMPARE PROBABILITY CALIBRATION
    # --------------------------------------------------

    raw_oof_metrics = calculate_probability_metrics(
        y_train,
        raw_oof,
    )

    calibrated_oof_metrics = calculate_probability_metrics(
        y_train,
        calibrated_oof,
    )

    calibration_comparison = pd.DataFrame([
        {
            "model": "Uncalibrated Logistic Regression",
            **raw_oof_metrics,
        },
        {
            "model": "Sigmoid Calibrated Logistic Regression",
            **calibrated_oof_metrics,
        },
    ])

    calibration_comparison.to_csv(
        REPORT_DIR / "calibration_comparison.csv",
        index=False,
    )

    print("\n========== OOF CALIBRATION COMPARISON ==========\n")

    print(calibration_comparison.to_string(index=False))

    # --------------------------------------------------
    # 7. SELECT THRESHOLDS USING TRAINING DATA ONLY
    # --------------------------------------------------

    best_balanced, balanced_results = select_threshold(
        y_train,
        calibrated_oof,
        metric="balanced_accuracy",
    )

    best_f1, f1_results = select_threshold(
        y_train,
        calibrated_oof,
        metric="f1",
    )

    print("\n========== TRAINING THRESHOLD SELECTION ==========\n")

    print(
        "Best balanced accuracy threshold:",
        best_balanced["threshold"],
    )

    print(
        "Best training balanced accuracy:",
        round(best_balanced["score"], 4),
    )

    print(
        "Best F1 threshold:",
        best_f1["threshold"],
    )

    print(
        "Best training F1:",
        round(best_f1["score"], 4),
    )

    threshold_candidates = []

    for item in balanced_results:
        threshold_candidates.append({
            "selection_metric": "balanced_accuracy",
            **item,
        })

    for item in f1_results:
        threshold_candidates.append({
            "selection_metric": "f1",
            **item,
        })

    pd.DataFrame(threshold_candidates).to_csv(
        REPORT_DIR / "threshold_selection_oof.csv",
        index=False,
    )

    selected_thresholds = {
        "default": 0.50,
        "balanced_accuracy": best_balanced["threshold"],
        "f1": best_f1["threshold"],
    }

    # --------------------------------------------------
    # 8. FIT MODELS ON FULL TRAINING PARTITION
    # --------------------------------------------------

    print("\nFitting final models on training data...")

    raw_model = build_base_model()
    raw_model.fit(X_train, y_train)

    calibrated_model = CalibratedClassifierCV(
        estimator=build_base_model(),
        method="sigmoid",
        cv=inner_cv,
        ensemble=True,
    )

    calibrated_model.fit(X_train, y_train)

    # --------------------------------------------------
    # 9. FINAL HELD-OUT PROBABILITY EVALUATION
    # --------------------------------------------------

    raw_test_probabilities = (
        raw_model.predict_proba(X_test)[:, 1]
    )

    calibrated_test_probabilities = (
        calibrated_model.predict_proba(X_test)[:, 1]
    )

    raw_test_metrics = calculate_probability_metrics(
        y_test,
        raw_test_probabilities,
    )

    calibrated_test_metrics = calculate_probability_metrics(
        y_test,
        calibrated_test_probabilities,
    )

    # --------------------------------------------------
    # 10. TEST THRESHOLD ANALYSIS
    # --------------------------------------------------

    test_threshold_results = []

    for name, threshold in selected_thresholds.items():

        result = calculate_classification_metrics(
            y_test,
            calibrated_test_probabilities,
            threshold,
        )

        result["threshold_selection"] = name

        test_threshold_results.append(result)

    threshold_test_df = pd.DataFrame(
        test_threshold_results
    )

    threshold_test_df.to_csv(
        REPORT_DIR / "threshold_test_comparison.csv",
        index=False,
    )

    print("\n========== HELD-OUT PROBABILITY METRICS ==========\n")

    print("Uncalibrated:")
    print(json.dumps(raw_test_metrics, indent=4))

    print("\nSigmoid calibrated:")
    print(json.dumps(calibrated_test_metrics, indent=4))

    print("\n========== HELD-OUT THRESHOLD COMPARISON ==========\n")

    print(
        threshold_test_df.to_string(index=False)
    )

    # --------------------------------------------------
    # 11. SAVE CALIBRATION RELIABILITY DATA
    # --------------------------------------------------

    save_calibration_bins(
        y_train,
        calibrated_oof,
        REPORT_DIR / "calibration_bins_oof.csv",
    )

    save_calibration_bins(
        y_test,
        calibrated_test_probabilities,
        REPORT_DIR / "calibration_bins_test.csv",
    )

    # --------------------------------------------------
    # 12. SAVE CALIBRATED MODEL
    # --------------------------------------------------

    model_path = (
        ARTIFACT_DIR / "calibrated_logistic_regression.joblib"
    )

    joblib.dump(calibrated_model, model_path)

    # --------------------------------------------------
    # 13. SAVE EXPERIMENT REPORT
    # --------------------------------------------------

    report = {
        "experiment": "Probability calibration and threshold analysis",
        "dataset": DATASET_PATH.name,
        "dataset_rows": len(df),
        "training_rows": len(X_train),
        "testing_rows": len(X_test),
        "base_model": "Logistic Regression C=1.0",
        "calibration_method": "sigmoid",
        "outer_cv_folds": CV_FOLDS,
        "inner_calibration_cv_folds": CV_FOLDS,
        "random_state": RANDOM_STATE,
        "oof_probability_metrics": {
            "uncalibrated": raw_oof_metrics,
            "sigmoid_calibrated": calibrated_oof_metrics,
        },
        "selected_thresholds_from_training": selected_thresholds,
        "heldout_probability_metrics": {
            "uncalibrated": raw_test_metrics,
            "sigmoid_calibrated": calibrated_test_metrics,
        },
        "heldout_threshold_metrics": test_threshold_results,
        "caveat": (
            "All labels are synthetic. Calibration and "
            "threshold performance measure agreement with "
            "the synthetic target, not real-world outcomes."
        ),
    }

    report_path = (
        REPORT_DIR / "calibration_threshold_report.json"
    )

    report_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\n========== ANALYSIS COMPLETED ==========\n")

    print("Calibrated model saved:", model_path)
    print("Experiment report:", report_path)
    print("Calibration comparison saved.")
    print("Threshold reports saved.")
    print("Reliability bins saved.")


if __name__ == "__main__":
    main()
