
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
# import shap
from ml.prediction_service import (
    EXPECTED_FEATURES,
    THRESHOLD,
    predict_student,
)

from scipy.special import expit
from sklearn.model_selection import train_test_split


# --------------------------------------------------
# PROJECT PATHS AND CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

MODEL_PATH = (
    PROJECT_ROOT
    / "ml/artifacts/selected_model.joblib"
)

TARGET = "Internship_Success"
RANDOM_STATE = 42


# --------------------------------------------------
# SHARED TEST FIXTURES
# --------------------------------------------------


@pytest.fixture(scope="module")
def project_data():

    assert DATA_PATH.exists(), f"Dataset not found: {DATA_PATH}"
    assert MODEL_PATH.exists(), f"Model not found: {MODEL_PATH}"

    df = pd.read_csv(DATA_PATH, keep_default_na=False)

    # Preserve all 22 original predictors for dataset-schema validation.
    X_all = df.drop(columns=[TARGET])

    # Use only the 18 approved features for model operations.
    X = df.loc[:, EXPECTED_FEATURES]

    y = df[TARGET].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    model = joblib.load(MODEL_PATH)

    return {
        "df": df,
        "X_all": X_all,
        "X": X,
        "y": y,
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "model": model,
    }



# --------------------------------------------------
# TEST 1: DATASET SCHEMA AND TARGET
# --------------------------------------------------

def test_dataset_schema_and_target(project_data):

    df = project_data["df"]
    X = project_data["X_all"]
    y = project_data["y"]

    assert len(df) == 74999
    assert len(X.columns) == 22
    assert TARGET not in X.columns

    assert y.isin([0, 1]).all()
    assert y.notna().all()

    assert not df.duplicated().any()

    assert list(df.columns)[-1] == TARGET


# --------------------------------------------------
# TEST 2: MODEL ARTIFACT STRUCTURE
# --------------------------------------------------

def test_model_artifact_structure(project_data):

    model = project_data["model"]

    assert hasattr(model, "named_steps")

    assert "preprocessor" in model.named_steps
    assert "classifier" in model.named_steps

    preprocessor = model.named_steps["preprocessor"]
    classifier = model.named_steps["classifier"]

    assert hasattr(preprocessor, "transform")
    assert hasattr(classifier, "predict_proba")

    assert len(preprocessor.get_feature_names_out()) == 55


# --------------------------------------------------
# TEST 3: PREPROCESSING OUTPUT
# --------------------------------------------------

def test_preprocessing_output_is_finite(project_data):

    model = project_data["model"]
    X_test = project_data["X_test"]

    sample = X_test.iloc[:128]

    transformed = (
        model.named_steps["preprocessor"].transform(sample)
    )

    assert transformed.shape == (128, 55)

    if hasattr(transformed, "toarray"):
        values = transformed.data
    else:
        values = np.asarray(transformed)

    assert np.isfinite(values).all()


# --------------------------------------------------
# TEST 4: PREDICTION PROBABILITY
# --------------------------------------------------

def test_prediction_probability(project_data):

    model = project_data["model"]
    X_test = project_data["X_test"]

    sample = X_test.iloc[:100]

    probabilities = model.predict_proba(sample)

    assert probabilities.shape == (100, 2)
    assert np.isfinite(probabilities).all()

    assert np.all(probabilities >= 0)
    assert np.all(probabilities <= 1)

    # Each row's class probabilities must sum to 1.
    np.testing.assert_allclose(
        probabilities.sum(axis=1),
        np.ones(100),
        atol=1e-7
    )


# --------------------------------------------------
# TEST 5: PREDICTION CLASS
# --------------------------------------------------

def test_prediction_class_matches_probability(project_data):

    model = project_data["model"]
    X_test = project_data["X_test"]

    sample = X_test.iloc[:100]

    probabilities = model.predict_proba(sample)[:, 1]
    predictions = model.predict(sample)

    # expected_predictions = (probabilities >= 0.50).astype(int)
    expected_predictions = (probabilities >= THRESHOLD).astype(int)

    np.testing.assert_array_equal(
        predictions,
        expected_predictions
    )


# --------------------------------------------------
# TEST 6: UNKNOWN CATEGORICAL VALUES
# --------------------------------------------------


def test_unknown_categories_are_handled(project_data):

    model = project_data["model"]
    X_test = project_data["X_test"]

    sample = X_test.iloc[[0]].copy()

    # This is an unseen category in a current model input field.
    sample.loc[:, "Primary Target Roles"] = "Unseen_Test_Role"

    probabilities = model.predict_proba(sample)

    assert probabilities.shape == (1, 2)
    assert np.isfinite(probabilities).all()

    assert np.all(probabilities >= 0)
    assert np.all(probabilities <= 1)

    assert np.isclose(probabilities.sum(), 1.0, atol=1e-7)


# --------------------------------------------------
# TEST 7: PROBABILITY AND LOG-ODDS CONSISTENCY
# --------------------------------------------------

def test_probability_matches_decision_score(project_data):

    model = project_data["model"]
    X_test = project_data["X_test"]

    sample = X_test.iloc[:100]

    classifier = model.named_steps["classifier"]
    preprocessor = model.named_steps["preprocessor"]

    transformed = preprocessor.transform(sample)

    decision_scores = classifier.decision_function(transformed)

    reconstructed_probabilities = expit(decision_scores)

    actual_probabilities = model.predict_proba(sample)[:, 1]

    np.testing.assert_allclose(
        actual_probabilities,
        reconstructed_probabilities,
        atol=1e-7
    )


# --------------------------------------------------
# TEST 8: SHAP ADDITIVE RECONSTRUCTION
# --------------------------------------------------

def test_shap_additive_reconstruction(project_data):

    X_test = project_data["X_test"]

    # Explain one held-out student using the production prediction service.
    sample_raw = X_test.iloc[0].to_dict()

    result = predict_student(
        sample_raw,
        include_explanation=True,
    )

    explanation = result["explanation"]

    assert explanation is not None
    assert explanation["method"] == "Permutation SHAP"
    assert explanation["output_space"] == "probability"

    assert len(
        explanation["all_feature_contributions"]
    ) == 18

    assert explanation["reconstruction_error"] < 1e-3

    contributions = explanation["all_feature_contributions"]

    assert len(contributions) == 18

    contribution_values = np.array(
        [item["contribution"] for item in contributions],
        dtype=float,
    )

    assert np.isfinite(contribution_values).all()

    reconstructed_probability = (
        explanation["base_value_probability"]
        + contribution_values.sum()
    )

    assert reconstructed_probability == pytest.approx(
        result["internship_success_probability"],
        abs=1e-3,
    )

    assert explanation["reconstructed_probability"] == pytest.approx(
        result["internship_success_probability"],
        abs=1e-3,
    )
