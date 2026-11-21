
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

# Make ml/preprocessing.py importable.
sys.path.insert(0, str(ROOT / "ml"))

from preprocessing import EXPECTED_FEATURES

MODEL_PATH = ROOT / "ml/artifacts/selected_model.joblib"

DATA_PATH = (
    ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

print("\n========== MODEL ARTIFACT VERIFICATION ==========\n")

if not MODEL_PATH.exists():
    raise FileNotFoundError(MODEL_PATH)

model = joblib.load(MODEL_PATH)

print("Model loaded:", type(model).__name__)
print("Pipeline steps:", list(model.named_steps.keys()))

preprocessor = model.named_steps["preprocessor"]
classifier = model.named_steps["classifier"]

print("Classifier:", type(classifier).__name__)

# Verify saved input feature schema.
saved_features = list(preprocessor.feature_names_in_)

print("\nSaved input features:", len(saved_features))
print("Expected input features:", len(EXPECTED_FEATURES))

assert saved_features == EXPECTED_FEATURES
assert "Diploma Percentage" not in saved_features
assert "Has Diploma" not in saved_features

# Verify transformed feature count.
df = pd.read_csv(DATA_PATH, keep_default_na=False)

sample = df.loc[:4, EXPECTED_FEATURES]

transformed = preprocessor.transform(sample)

print("Transformed feature count:", transformed.shape[1])

# Test actual prediction.
probabilities = model.predict_proba(sample)

assert probabilities.shape == (5, 2)
assert np.isfinite(probabilities).all()
assert np.allclose(
    probabilities.sum(axis=1),
    1.0,
    atol=1e-6,
)

print("\nSample predictions:")

for index, probability in enumerate(probabilities):
    print(
        f"Record {index + 1}: "
        f"Failure={probability[0]:.4f}, "
        f"Success={probability[1]:.4f}"
    )

print("\nMODEL ARTIFACT VERIFICATION PASSED.")
