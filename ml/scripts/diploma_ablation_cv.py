
from pathlib import Path

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

TARGET = "Internship_Success"

DIPLOMA_FEATURES = [
    "Diploma Percentage",
    "Has Diploma",
]

df = pd.read_csv(DATA_PATH, keep_default_na=False)

X = df.drop(columns=[TARGET])
y = df[TARGET].astype(int)

experiments = {
    "A_All_22_Features": X.columns.tolist(),
    "B_Without_Diploma_20_Features": [
        col for col in X.columns
        if col not in DIPLOMA_FEATURES
    ],
}

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42,
)

scoring = {
    "roc_auc": "roc_auc",
    "balanced_accuracy": "balanced_accuracy",
    "f1_macro": "f1_macro",
    "neg_brier": "neg_brier_score",
}

results = []

for experiment_name, features in experiments.items():

    numeric_features = [
        col for col in features
        if pd.api.types.is_numeric_dtype(X[col])
    ]

    categorical_features = [
        col for col in features
        if col not in numeric_features
    ]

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
                    (
                        "imputer",
                        SimpleImputer(strategy="most_frequent"),
                    ),
                    (
                        "onehot",
                        OneHotEncoder(
                            handle_unknown="ignore",
                            min_frequency=50,
                        ),
                    ),
                ]),
                categorical_features,
            ),
        ]
    )

    model = Pipeline([
        ("preprocessor", preprocessor),
        (
            "classifier",
            LogisticRegression(
                C=0.1,
                max_iter=500,
            ),
        ),
    ])

    scores = cross_validate(
        model,
        X[features],
        y,
        cv=cv,
        scoring=scoring,
        n_jobs=-1,
        return_train_score=False,
    )

    result = {
        "experiment": experiment_name,
        "feature_count": len(features),
    }

    for metric in scoring:
        values = scores[f"test_{metric}"]

        if metric == "neg_brier":
            values = -values
            metric_name = "brier"
        else:
            metric_name = metric

        result[f"{metric_name}_mean"] = values.mean()
        result[f"{metric_name}_std"] = values.std()

    results.append(result)

results_df = pd.DataFrame(results)

print("\n5-FOLD CROSS-VALIDATION RESULTS")
print(results_df.to_string(index=False))

output_path = ROOT / "ml/reports/diploma_ablation_cv_results.csv"
output_path.parent.mkdir(parents=True, exist_ok=True)
results_df.to_csv(output_path, index=False)

print(f"\nSaved results to: {output_path}")
