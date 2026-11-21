
from pathlib import Path
import sys

import pandas as pd
from sklearn.model_selection import train_test_split

import numpy as np
from scipy import sparse

# Make the ml directory importable
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "ml"))

from preprocessing import (
    TARGET_COLUMN,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
    build_preprocessor,
)


DATASET_PATH = (
    PROJECT_ROOT
    / "ml"
    / "data"
    / "raw"
    / "internship_success_dataset_v9_corrected.csv"
)


def main():

    print("\n========== PREPROCESSING TEST ==========\n")

    # 1. Load dataset
    df = pd.read_csv(
        DATASET_PATH,
        low_memory=False,
        keep_default_na=False,
    )

    X = df.drop(columns=[TARGET_COLUMN])
    y = df[TARGET_COLUMN].astype(int)

    print("Dataset shape:", df.shape)
    print("Predictor shape:", X.shape)

    # 2. Verify feature definitions
    expected_features = NUMERIC_FEATURES + CATEGORICAL_FEATURES

    assert len(NUMERIC_FEATURES) == 9
    assert len(CATEGORICAL_FEATURES) == 13
    assert len(expected_features) == 22
    assert set(expected_features) == set(X.columns)

    print("\n[PASS] All 22 predictors are accounted for.")
    print("[PASS] Numerical features:", len(NUMERIC_FEATURES))
    print("[PASS] Categorical features:", len(CATEGORICAL_FEATURES))

    # 3. Split BEFORE fitting preprocessing
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    print("\nTraining rows:", len(X_train))
    print("Testing rows:", len(X_test))

    # 4. Build and fit on training data only
    preprocessor = build_preprocessor()

    X_train_processed = preprocessor.fit_transform(X_train)

    # 5. Transform test data without fitting again
    X_test_processed = preprocessor.transform(X_test)

    # 6. Inspect results
    print("\nProcessed training shape:", X_train_processed.shape)
    print("Processed testing shape:", X_test_processed.shape)

    print("\nTraining target distribution:")
    print(y_train.value_counts().sort_index())

    print("\nTesting target distribution:")
    print(y_test.value_counts().sort_index())

    # # 7. Final assertions
    # assert X_train_processed.shape[0] == len(X_train)
    # assert X_test_processed.shape[0] == len(X_test)

    # assert X_train_processed.shape[1] == X_test_processed.shape[1]

    # assert X_train_processed.shape[1] > len(NUMERIC_FEATURES)

    # assert not pd.isna(X_train_processed.data).any() if hasattr(
    #     X_train_processed, "data"
    # ) else not pd.isna(X_train_processed).any()

    # print("\n[PASS] Preprocessing fitted on training data.")
    # print("[PASS] Test data transformed successfully.")
    # print("[PASS] Training and testing feature dimensions match.")

    # print("\n========== TEST COMPLETED ==========\n")


    # 7. Final assertions

    assert X_train_processed.shape[0] == len(X_train)
    assert X_test_processed.shape[0] == len(X_test)

    assert X_train_processed.shape[1] == X_test_processed.shape[1]
    assert X_train_processed.shape[1] > len(NUMERIC_FEATURES)

    # Correctly inspect dense and sparse matrices
    def check_finite_values(matrix, name):

        if sparse.issparse(matrix):
            values = matrix.data
        else:
            values = np.asarray(matrix)

        invalid_count = int((~np.isfinite(values)).sum())

        assert invalid_count == 0, (
            f"{name} contains {invalid_count} NaN or infinite values"
        )

        print(f"[PASS] {name} contains no NaN or infinite values.")


    check_finite_values(
        X_train_processed,
        "Training output"
    )

    check_finite_values(
        X_test_processed,
        "Testing output"
    )

    print("\n[PASS] Preprocessing fitted on training data.")
    print("[PASS] Test data transformed successfully.")
    print("[PASS] Training and testing feature dimensions match.")

    print("\n========== TEST COMPLETED ==========\n")



if __name__ == "__main__":
    main()
