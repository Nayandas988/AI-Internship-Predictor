
from pathlib import Path
import json

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    roc_auc_score,
    brier_score_loss,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
OUTPUT_PATH = ROOT / "ml/reports/feature_ablation_results.csv"

TARGET = "Internship_Success"
DIPLOMA_FEATURES = ["Diploma Percentage", "Has Diploma"]

df = pd.read_csv(DATA_PATH, keep_default_na=False)

X = df.drop(columns=[TARGET])
y = df[TARGET].astype(int)

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y,
)

experiments = {
    "A_All_22_Features": X.columns.tolist(),
    "B_Without_Diploma_20_Features": [
        c for c in X.columns if c not in DIPLOMA_FEATURES
    ],
    "C_Diploma_Only": DIPLOMA_FEATURES,
}

results = []

for experiment_name, features in experiments.items():

    numeric_features = X_train[features].select_dtypes(
        exclude="object"
    ).columns.tolist()

    categorical_features = X_train[features].select_dtypes(
        include="object"
    ).columns.tolist()

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scaler", StandardScaler()),
                ]),
                numeric_features,
            ),
            (
                "cat",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("onehot", OneHotEncoder(
                        handle_unknown="ignore",
                        min_frequency=50,
                    )),
                ]),
                categorical_features,
            ),
        ]
    )

    model = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(
            C=0.1,
            max_iter=500,
        )),
    ])

    model.fit(X_train[features], y_train)

    probabilities = model.predict_proba(X_test[features])[:, 1]
    predictions = (probabilities >= 0.50).astype(int)

    results.append({
        "experiment": experiment_name,
        "feature_count": len(features),
        "accuracy": accuracy_score(y_test, predictions),
        "balanced_accuracy": balanced_accuracy_score(
            y_test, predictions
        ),
        "macro_f1": f1_score(
            y_test, predictions, average="macro"
        ),
        "roc_auc": roc_auc_score(y_test, probabilities),
        "brier_score": brier_score_loss(
            y_test, probabilities
        ),
    })

    print(f"Completed: {experiment_name}")

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

results_df = pd.DataFrame(results)
results_df.to_csv(OUTPUT_PATH, index=False)

print("\nFEATURE ABLATION RESULTS")
print(results_df.to_string(index=False))

print(f"\nSaved results to: {OUTPUT_PATH}")
