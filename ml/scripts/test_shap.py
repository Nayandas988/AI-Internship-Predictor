
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
MODEL_PATH = PROJECT_ROOT / "ml/artifacts/selected_model.joblib"

print("Loading dataset and model...")

df = pd.read_csv(DATA_PATH, keep_default_na=False)

X = df.drop(columns=["Internship_Success"])
y = df["Internship_Success"].astype(int)

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

model = joblib.load(MODEL_PATH)

preprocessor = model.named_steps["preprocessor"]
classifier = model.named_steps["classifier"]

print("Transforming training and test data...")

X_train_transformed = preprocessor.transform(X_train)
X_test_transformed = preprocessor.transform(X_test)

print("Training transformed shape:", X_train_transformed.shape)
print("Test transformed shape:", X_test_transformed.shape)

# Use a small background sample to limit memory consumption.
background = X_train_transformed[:1000]
test_sample = X_test_transformed[:10]

print("Creating SHAP LinearExplainer...")

explainer = shap.LinearExplainer(
    classifier,
    background
)

shap_values = explainer(test_sample)

print("\n========== SHAP TEST RESULTS ==========")
print("SHAP version:", shap.__version__)
print("SHAP values shape:", shap_values.values.shape)
print("Base values shape:", np.asarray(shap_values.base_values).shape)

# Check SHAP additive consistency in log-odds space.
log_odds = classifier.decision_function(test_sample)

reconstructed = (
    np.asarray(shap_values.base_values).reshape(-1)
    + shap_values.values.sum(axis=1)
)

max_error = np.max(np.abs(log_odds - reconstructed))

print("Maximum additive reconstruction error:", max_error)

if max_error > 1e-5:
    raise AssertionError("SHAP additive consistency check failed.")

print("\nSHAP LinearExplainer test passed.")
