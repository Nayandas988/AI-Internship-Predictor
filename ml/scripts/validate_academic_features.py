
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "ml"
    / "data"
    / "raw"
    / "internship_success_dataset_v9_corrected.csv"
)

df = pd.read_csv(DATASET_PATH, low_memory=False)

columns = [
    "CGPA",
    "10th Percentage",
    "12th Percentage",
    "Diploma Percentage",
]

print("=== ACADEMIC FEATURE VALIDATION ===")

for col in columns:
    values = pd.to_numeric(df[col], errors="coerce")

    print(f"\n{col}")
    print("Minimum:", values.min())
    print("Maximum:", values.max())
    print("Missing:", values.isna().sum())

    if col == "CGPA":
        invalid = ((values < 0) | (values > 10)).sum()
    else:
        invalid = ((values < 0) | (values > 100)).sum()

    print("Out-of-range values:", invalid)

print("\n=== DIPLOMA LOGIC VALIDATION ===")

invalid_diploma = (
    ((df["Has Diploma"] == 0) & (df["Diploma Percentage"] != 0))
    |
    ((df["Has Diploma"] == 1) & (df["Diploma Percentage"] <= 0))
)

print("Diploma consistency violations:", invalid_diploma.sum())
