
from pathlib import Path
import hashlib
import json
import sys

import pandas as pd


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
REPORT_PATH = REPORT_DIR / "dataset_validation_report.json"

EXPECTED_ROWS = 74999

EXPECTED_COLUMNS = [
    "Graduation Year",
    "Department",
    "Primary Target Roles",
    "CGPA",
    "10th Percentage",
    "12th Percentage",
    "Diploma Percentage",
    "Active Backlogs",
    "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
    "Highest Contest Rating / Competitive Programming Level",
    "Number of Hackathons or Coding Competitions Participated In",
    "Hackathon / Technical Competition Wins or Finalist Finishes",
    "GitHub Activity & Version Control Usage",
    "Number of Completed Technical Projects on Resume",
    "Highest Complexity Level of Your Best Project",
    "Number of Relevant Technical Certifications Completed",
    "Prior Mini-Internship / Industrial Training / Research Internship",
    "Number of Mock Interviews Taken",
    "English Communication & Technical Explanation Confidence",
    "Quantitative Aptitude & Logical Reasoning Preparedness",
    "Position of Responsibility",
    "Has Diploma",
    "Internship_Success",
]

NUMERIC_RANGES = {
    "CGPA": (0, 10),
    "10th Percentage": (0, 100),
    "12th Percentage": (0, 100),
    "Diploma Percentage": (0, 100),
}

ALLOWED_INTERNSHIP_VALUES = {
    "Unpaid / Training-based internship",
    "Paid technical internship",
    "None",
}


# --------------------------------------------------
# 2. VALIDATION HELPERS
# --------------------------------------------------

results = []
errors = []


def record_check(name, passed, details):
    status = "PASS" if passed else "FAIL"

    results.append({
        "check": name,
        "status": status,
        "details": str(details),
    })

    print(f"[{status}] {name}: {details}")

    if not passed:
        errors.append(name)


def calculate_sha256(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


# --------------------------------------------------
# 3. CHECK DATASET FILE
# --------------------------------------------------

print("\n========== DATASET VALIDATION ==========\n")

if not DATASET_PATH.exists():
    record_check(
        "Dataset file exists",
        False,
        f"File not found: {DATASET_PATH}",
    )

    sys.exit(1)

record_check(
    "Dataset file exists",
    True,
    DATASET_PATH,
)

dataset_hash = calculate_sha256(DATASET_PATH)

print(f"\nSHA-256: {dataset_hash}")


# --------------------------------------------------
# 4. LOAD DATASET
# --------------------------------------------------

try:
    df = pd.read_csv(
        DATASET_PATH,
        low_memory=False,
        keep_default_na=False,
    )
except Exception as exc:
    record_check(
        "Dataset loading",
        False,
        exc,
    )
    sys.exit(1)

record_check(
    "Dataset loading",
    True,
    f"Loaded {len(df)} rows and {len(df.columns)} columns",
)


# --------------------------------------------------
# 5. SCHEMA VALIDATION
# --------------------------------------------------

actual_columns = list(df.columns)

missing_columns = sorted(
    set(EXPECTED_COLUMNS) - set(actual_columns)
)

unexpected_columns = sorted(
    set(actual_columns) - set(EXPECTED_COLUMNS)
)

schema_passed = (
    actual_columns == EXPECTED_COLUMNS
)

record_check(
    "Exact column schema",
    schema_passed,
    {
        "expected_columns": len(EXPECTED_COLUMNS),
        "actual_columns": len(actual_columns),
        "missing_columns": missing_columns,
        "unexpected_columns": unexpected_columns,
    },
)

record_check(
    "Dataset row count",
    len(df) == EXPECTED_ROWS,
    f"Expected {EXPECTED_ROWS}, found {len(df)}",
)


# Stop dependent checks if the schema is incorrect.
if not schema_passed:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "dataset": str(DATASET_PATH),
        "sha256": dataset_hash,
        "shape": list(df.shape),
        "checks": results,
        "errors": errors,
        "overall_status": "FAILED",
    }

    REPORT_PATH.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    sys.exit(1)


# --------------------------------------------------
# 6. MISSING AND BLANK VALUE CHECK
# --------------------------------------------------

blank_counts = (
    df.astype("string")
    .eq("")
    .sum()
)

blank_columns = {
    column: int(count)
    for column, count in blank_counts.items()
    if count > 0
}

record_check(
    "Blank values",
    len(blank_columns) == 0,
    blank_columns if blank_columns else "No blank values found",
)

# The literal category "None" is intentional.
# Do not convert it into a missing value.


# --------------------------------------------------
# 7. DUPLICATE ROW CHECK
# --------------------------------------------------

duplicate_count = int(df.duplicated().sum())

record_check(
    "Duplicate rows",
    duplicate_count == 0,
    f"Found {duplicate_count} duplicate rows",
)


# --------------------------------------------------
# 8. TARGET VALIDATION
# --------------------------------------------------

target = pd.to_numeric(
    df["Internship_Success"],
    errors="coerce",
)

target_valid = (
    target.notna().all()
    and set(target.unique()) == {0, 1}
)

target_counts = {
    str(int(key)): int(value)
    for key, value in target.value_counts().items()
}

record_check(
    "Target values",
    target_valid,
    {
        "allowed_values": [0, 1],
        "actual_counts": target_counts,
    },
)

record_check(
    "Target missing values",
    target.notna().all(),
    int(target.isna().sum()),
)


# --------------------------------------------------
# 9. ACADEMIC FEATURE VALIDATION
# --------------------------------------------------

for column, (minimum, maximum) in NUMERIC_RANGES.items():

    values = pd.to_numeric(
        df[column],
        errors="coerce",
    )

    invalid_conversion = values.isna().sum()

    out_of_range = (
        (values < minimum) | (values > maximum)
    ).sum()

    passed = (
        invalid_conversion == 0
        and out_of_range == 0
    )

    record_check(
        f"Range validation: {column}",
        passed,
        {
            "minimum": float(values.min()) if values.notna().any() else None,
            "maximum": float(values.max()) if values.notna().any() else None,
            "invalid_values": int(invalid_conversion),
            "out_of_range": int(out_of_range),
        },
    )


# --------------------------------------------------
# 10. DIPLOMA LOGIC VALIDATION
# --------------------------------------------------

has_diploma = pd.to_numeric(
    df["Has Diploma"],
    errors="coerce",
)

diploma_percentage = pd.to_numeric(
    df["Diploma Percentage"],
    errors="coerce",
)

binary_valid = (
    has_diploma.notna().all()
    and set(has_diploma.unique()) == {0, 1}
)

diploma_logic_invalid = (
    ((has_diploma == 0) & (diploma_percentage != 0))
    |
    ((has_diploma == 1) & (diploma_percentage <= 0))
)

diploma_logic_invalid = diploma_logic_invalid | (
    has_diploma.isna() | diploma_percentage.isna()
)

record_check(
    "Has Diploma binary values",
    binary_valid,
    sorted(has_diploma.dropna().unique().tolist()),
)

record_check(
    "Diploma consistency",
    int(diploma_logic_invalid.sum()) == 0,
    f"{int(diploma_logic_invalid.sum())} inconsistent rows",
)


# --------------------------------------------------
# 11. PRIOR INTERNSHIP CATEGORY VALIDATION
# --------------------------------------------------

internship_values = set(
    df[
        "Prior Mini-Internship / Industrial Training / Research Internship"
    ].unique()
)

invalid_internship_values = sorted(
    internship_values - ALLOWED_INTERNSHIP_VALUES
)

record_check(
    "Prior internship categories",
    len(invalid_internship_values) == 0,
    {
        "valid_categories": sorted(ALLOWED_INTERNSHIP_VALUES),
        "unexpected_categories": invalid_internship_values,
    },
)


# --------------------------------------------------
# 12. FINAL REPORT
# --------------------------------------------------

overall_status = "PASSED" if not errors else "FAILED"

report = {
    "dataset": str(DATASET_PATH),
    "sha256": dataset_hash,
    "rows": int(df.shape[0]),
    "columns": int(df.shape[1]),
    "target_column": "Internship_Success",
    "target_distribution": target_counts,
    "checks": results,
    "errors": errors,
    "overall_status": overall_status,
}

REPORT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_PATH.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8",
)

print("\n========== FINAL RESULT ==========\n")
print(f"Overall status: {overall_status}")
print(f"Passed checks: {len(results) - len(errors)}")
print(f"Failed checks: {len(errors)}")
print(f"Report saved to: {REPORT_PATH}")

if errors:
    print("\nFailed checks:")
    for error in errors:
        print(f"- {error}")

    sys.exit(1)

print("\nDataset validation completed successfully.")
