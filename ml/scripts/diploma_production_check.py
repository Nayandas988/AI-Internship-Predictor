
from pathlib import Path
import sys

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    make_scorer,
    balanced_accuracy_score,
    f1_score,
)
from sklearn.model_selection import (
    StratifiedKFold,
    cross_validate,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml"))

from preprocessing import (
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
)

DATA_PATH = (
    ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

TARGET = "Internship_Success"
DIPLOMA_FEATURES = ["Diploma Percentage", "Has Diploma"]

df = pd.read_csv(DATA_PATH, keep_default_na=False)

X = df.drop(columns=[TARGET])
y = pd.to_numeric(df[TARGET], errors="raise").astype(int)

# Match the production training script's split.
train_indices, _ = train_test_split(
    df.index,
    test_size=0.20,
    random_state=42,
    stratify=y,
)

X_train = X.loc[train_indices]
y_train = y.loc[train_indices]

experiments = {
    "A_All_22_Features": (
        NUMERIC_FEATURES.copy(),
        CATEGORICAL_FEATURES.copy(),
    ),
    "B_Without_Diploma_20_Features": (
        [
            col for col in NUMERIC_FEATURES
            if col not in DIPLOMA_FEATURES
        ],
        CATEGORICAL_FEATURES.copy(),
    ),
}

cv = StratifiedKFold(
    n_splits=3,
    shuffle=True,
    random_state=42,
)

scoring = {
    "roc_auc": "roc_auc",
    "balanced_accuracy": make_scorer(balanced_accuracy_score),
    "macro_f1": make_scorer(f1_score, average="macro"),
    "neg_brier": "neg_brier_score",
}

results = []

for name, (numeric_features, categorical_features) in experiments.items():

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scaler", StandardScaler()),
                ]),
                numeric_features,
            ),
            (
                "categorical",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("encoder", OneHotEncoder(
                        handle_unknown="ignore",
                        sparse_output=True,
                    )),
                ]),
                categorical_features,
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )

    model = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(
            C=1.0,
            max_iter=1000,
            random_state=42,
        )),
    ])

    features = numeric_features + categorical_features

    scores = cross_validate(
        model,
        X_train[features],
        y_train,
        cv=cv,
        scoring=scoring,
        n_jobs=1,
        error_score="raise",
    )

    row = {
        "experiment": name,
        "feature_count": len(features),
    }

    for metric in scoring:
        values = scores[f"test_{metric}"]

        if metric == "neg_brier":
            values = -values
            metric = "brier"

        row[f"{metric}_mean"] = values.mean()
        row[f"{metric}_std"] = values.std(ddof=1)

    results.append(row)

results_df = pd.DataFrame(results)

print("\nPRODUCTION-CONFIGURATION CV RESULTS")
print(results_df.to_string(index=False))

output_path = ROOT / "ml/reports/diploma_production_check.csv"
output_path.parent.mkdir(parents=True, exist_ok=True)
results_df.to_csv(output_path, index=False)

print(f"\nSaved results to: {output_path}")
