
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer

from sklearn.model_selection import train_test_split

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    matthews_corrcoef,
    cohen_kappa_score,
    brier_score_loss,
    log_loss,
    classification_report
)

warnings.filterwarnings("ignore")

# ============================================================
# 1. PATH CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = (
    ROOT / "data" / "raw" /
    "internship_success_dataset_v9_corrected.csv"
)

REPORT_DIR = ROOT / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "Internship_Success"
RANDOM_STATE = 42
TEST_SIZE = 0.20
THRESHOLD = 0.50


# ============================================================
# 2. LOAD AND VALIDATE DATASET
# ============================================================

def load_dataset():

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"\nDataset not found:\n{DATA_PATH}\n\n"
            "Place the v9 CSV inside ml/data/raw/."
        )

    df = pd.read_csv(DATA_PATH)

    print("\n" + "=" * 65)
    print("V9 DATASET VALIDATION")
    print("=" * 65)

    print("Dataset shape:", df.shape)
    print("Target column:", TARGET)

    if TARGET not in df.columns:
        raise ValueError(f"Target column '{TARGET}' not found.")

    if df[TARGET].isna().any():
        raise ValueError("Target contains missing values.")

    unique_values = set(df[TARGET].unique())

    if not unique_values.issubset({0, 1}):
        raise ValueError(
            f"Unexpected target values: {unique_values}"
        )

    df[TARGET] = df[TARGET].astype(int)

    print("\nTarget distribution:")
    print(df[TARGET].value_counts().sort_index())

    print("\nTarget percentages:")
    print(
        (df[TARGET].value_counts(normalize=True) * 100)
        .sort_index()
        .round(2)
    )

    print("\nMissing values:", int(df.isna().sum().sum()))
    print("Duplicate rows:", int(df.duplicated().sum()))

    return df


# ============================================================
# 3. PREPROCESSING
# ============================================================

def create_preprocessor(X):

    numeric_features = X.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_features = X.select_dtypes(
        exclude=["number"]
    ).columns.tolist()

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler(with_mean=False))
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(
            handle_unknown="ignore",
            min_frequency=20
        ))
    ])

    transformers = []

    if numeric_features:
        transformers.append((
            "numeric",
            numeric_pipeline,
            numeric_features
        ))

    if categorical_features:
        transformers.append((
            "categorical",
            categorical_pipeline,
            categorical_features
        ))

    preprocessor = ColumnTransformer(
        transformers=transformers
    )

    return preprocessor, numeric_features, categorical_features


# ============================================================
# 4. DEFINE MODELS
# ============================================================

def get_models():

    return {
        "Logistic Regression": LogisticRegression(
            C=1.0,
            max_iter=1000,
            random_state=RANDOM_STATE
        ),

        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            min_samples_leaf=2,
            random_state=RANDOM_STATE,
            n_jobs=-1
        ),

        "Extra Trees": ExtraTreesClassifier(
            n_estimators=200,
            min_samples_leaf=2,
            random_state=RANDOM_STATE,
            n_jobs=-1
        )
    }


# ============================================================
# 5. MODEL EVALUATION
# ============================================================

def evaluate_model(name, model, X_train, X_test, y_train, y_test):

    print("\n" + "-" * 65)
    print("Training:", name)
    print("-" * 65)

    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]

    predictions = (
        probabilities >= THRESHOLD
    ).astype(int)

    cm = confusion_matrix(
        y_test,
        predictions,
        labels=[0, 1]
    )

    tn, fp, fn, tp = cm.ravel()

    specificity = (
        tn / (tn + fp)
        if (tn + fp) > 0 else 0
    )

    results = {
        "Model": name,
        "Accuracy": accuracy_score(y_test, predictions),
        "Balanced Accuracy": balanced_accuracy_score(
            y_test, predictions
        ),
        "Precision": precision_score(
            y_test, predictions, zero_division=0
        ),
        "Recall": recall_score(
            y_test, predictions, zero_division=0
        ),
        "Specificity": specificity,
        "F1 Score": f1_score(
            y_test, predictions, zero_division=0
        ),
        "ROC AUC": roc_auc_score(
            y_test, probabilities
        ),
        "PR AUC": average_precision_score(
            y_test, probabilities
        ),
        "MCC": matthews_corrcoef(
            y_test, predictions
        ),
        "Cohen Kappa": cohen_kappa_score(
            y_test, predictions
        ),
        "Brier Score": brier_score_loss(
            y_test, probabilities
        ),
        "Log Loss": log_loss(
            y_test, probabilities
        ),
        "True Negative": int(tn),
        "False Positive": int(fp),
        "False Negative": int(fn),
        "True Positive": int(tp)
    }

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            predictions,
            target_names=["Unsuccessful", "Successful"],
            zero_division=0
        )
    )

    print("Confusion Matrix:")
    print(cm)

    print("\nEvaluation Metrics:")

    for metric, value in results.items():
        if isinstance(value, (float, np.floating)):
            print(f"{metric:22s}: {value:.4f}")

    return results


# ============================================================
# 6. MAIN EXECUTION
# ============================================================

def main():

    df = load_dataset()

    X = df.drop(columns=[TARGET])
    y = df[TARGET]

    print("\nNumber of predictors:", X.shape[1])

    preprocessor, numeric, categorical = (
        create_preprocessor(X)
    )

    print("Numeric features:", len(numeric))
    print("Categorical features:", len(categorical))

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y
    )

    print("\nTraining rows:", len(X_train))
    print("Testing rows:", len(X_test))
    print("Decision threshold:", THRESHOLD)

    all_results = []

    for name, classifier in get_models().items():

        pipeline = Pipeline([
            ("preprocessing", preprocessor),
            ("classifier", classifier)
        ])

        result = evaluate_model(
            name,
            pipeline,
            X_train,
            X_test,
            y_train,
            y_test
        )

        all_results.append(result)

    # --------------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------------

    results_df = pd.DataFrame(all_results)

    results_df = results_df.sort_values(
        by="ROC AUC",
        ascending=False
    )

    csv_path = REPORT_DIR / "v9_model_comparison.csv"
    json_path = REPORT_DIR / "v9_model_comparison.json"

    results_df.to_csv(csv_path, index=False)

    json_path.write_text(
        json.dumps(
            results_df.to_dict(orient="records"),
            indent=4
        ),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)
    print("FINAL MODEL COMPARISON")
    print("=" * 65)

    display_columns = [
        "Model",
        "Accuracy",
        "Balanced Accuracy",
        "Precision",
        "Recall",
        "F1 Score",
        "ROC AUC",
        "PR AUC",
        "MCC"
    ]

    print(
        results_df[display_columns]
        .to_string(index=False, float_format=lambda x: f"{x:.4f}")
    )

    print("\nReports saved:")
    print(csv_path)
    print(json_path)

    print("\nNOTE:")
    print(
        "These metrics measure performance on synthetic labels. "
        "They do not establish real-world internship prediction validity."
    )

    print("\nEvaluation completed successfully.")


if __name__ == "__main__":
    main()
