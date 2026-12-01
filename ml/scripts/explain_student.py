"""
Generate individual student SHAP explanations.

Predictive model:
    18 approved input features.

Student profile:
    22 fields in total. Four profile fields are retained for reporting
    but excluded from model prediction and SHAP explanations:
    Graduation Year, Department, Diploma Percentage, Has Diploma.

Explanation method:
    Model-agnostic permutation SHAP on a numeric representation of the
    original 18 features. Categorical values are internally encoded as
    integer category IDs for masking, then decoded to their original
    values before calling the fitted model pipeline. This keeps each
    masked categorical feature at a valid observed category.

Explained output:
    P(Internship_Success = 1).

The held-out test set is used for individual explanations only.
It is not used for model selection or tuning.
"""

import argparse
import json
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from sklearn.model_selection import train_test_split


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(PROJECT_ROOT / "ml"))

from preprocessing import (  # noqa: E402
    TARGET_COLUMN,
    EXPECTED_FEATURES,
    NUMERIC_FEATURES,
    CATEGORICAL_FEATURES,
)

DATA_PATH = (
    PROJECT_ROOT
    / "ml"
    / "data"
    / "raw"
    / "internship_success_dataset_v9_corrected.csv"
)

MODEL_PATH = (
    PROJECT_ROOT
    / "ml"
    / "artifacts"
    / "selected_model.joblib"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "ml"
    / "reports"
    / "shap_explanations"
)

TARGET = TARGET_COLUMN

EXCLUDED_PROFILE_FEATURES = [
    "Graduation Year",
    "Department",
    "Diploma Percentage",
    "Has Diploma",
]

THRESHOLD = 0.50
BACKGROUND_SIZE = 100
PERMUTATION_COUNT = 10
RANDOM_STATE = 42
TEST_SIZE = 0.20
RECONSTRUCTION_TOLERANCE = 1e-3


# --------------------------------------------------
# 2. VALIDATION AND ENCODING HELPERS
# --------------------------------------------------

def validate_feature_configuration():
    """Verify the shared 18-feature configuration."""

    if len(EXPECTED_FEATURES) != 18:
        raise ValueError(
            f"Expected 18 model features, found {len(EXPECTED_FEATURES)}."
        )

    if EXPECTED_FEATURES != NUMERIC_FEATURES + CATEGORICAL_FEATURES:
        raise ValueError(
            "EXPECTED_FEATURES does not match the shared "
            "numeric and categorical feature ordering."
        )

    if set(EXPECTED_FEATURES) & set(EXCLUDED_PROFILE_FEATURES):
        raise ValueError(
            "An excluded profile field appears in model features."
        )

    if len(EXCLUDED_PROFILE_FEATURES) != 4:
        raise ValueError(
            "Expected exactly four excluded profile fields."
        )


def validate_model_schema(model):
    """Verify that the saved model expects exactly 18 input features."""

    if not hasattr(model, "named_steps"):
        raise TypeError("Expected a fitted scikit-learn Pipeline.")

    if (
        "preprocessor" not in model.named_steps
        or "classifier" not in model.named_steps
    ):
        raise ValueError(
            "Model must contain preprocessor and classifier steps."
        )

    preprocessor = model.named_steps["preprocessor"]
    classifier = model.named_steps["classifier"]

    if not hasattr(preprocessor, "feature_names_in_"):
        raise ValueError(
            "Fitted preprocessor does not expose input feature names."
        )

    saved_features = list(preprocessor.feature_names_in_)

    if saved_features != EXPECTED_FEATURES:
        raise ValueError(
            "Saved model feature schema does not match "
            "the expected 18-feature configuration.\n"
            f"Saved: {saved_features}\n"
            f"Expected: {EXPECTED_FEATURES}"
        )

    if not hasattr(classifier, "classes_"):
        raise ValueError(
            "Classifier does not expose fitted class labels."
        )

    if not np.array_equal(
        np.asarray(classifier.classes_),
        np.array([0, 1]),
    ):
        raise ValueError(
            "Classifier classes must be ordered exactly as [0, 1]."
        )

    if not hasattr(model, "predict_proba"):
        raise ValueError("Model must support predict_proba.")

    return classifier


def json_safe(value):
    """Convert NumPy and Pandas scalar values into JSON-safe values."""

    if isinstance(value, np.generic):
        value = value.item()

    if pd.isna(value):
        return None

    return value


def build_category_maps(X_train):
    """
    Build deterministic mappings for categorical features.

    Integer codes are used only by the SHAP masker. Before prediction,
    they are decoded to the original category values and passed through
    the unchanged fitted preprocessing/model pipeline.
    """

    category_to_code = {}
    code_to_category = {}

    for feature in CATEGORICAL_FEATURES:
        observed_categories = list(pd.unique(X_train[feature]))

        if not observed_categories:
            raise ValueError(
                f"No observed training categories for {feature}."
            )

        category_to_code[feature] = {
            category: code
            for code, category in enumerate(observed_categories)
        }

        code_to_category[feature] = {
            code: category
            for code, category in enumerate(observed_categories)
        }

    return category_to_code, code_to_category


def encode_for_shap(data, category_to_code):
    """
    Convert the original 18 columns to a numeric matrix for SHAP.

    Numeric columns retain their numeric values. Categorical columns
    become integer IDs corresponding to observed training categories.
    """

    if isinstance(data, pd.DataFrame):
        frame = data.loc[:, EXPECTED_FEATURES].copy()
    else:
        frame = pd.DataFrame(data, columns=EXPECTED_FEATURES)

    encoded = pd.DataFrame(index=frame.index)

    for feature in NUMERIC_FEATURES:
        encoded[feature] = pd.to_numeric(
            frame[feature],
            errors="raise",
        ).astype(float)

    for feature in CATEGORICAL_FEATURES:
        mapping = category_to_code[feature]
        codes = frame[feature].map(mapping)

        if codes.isna().any():
            unknown = frame.loc[codes.isna(), feature].unique().tolist()
            raise ValueError(
                f"Unknown category encountered for {feature}: {unknown}"
            )

        encoded[feature] = codes.astype(float)

    encoded = encoded.loc[:, EXPECTED_FEATURES]

    if not np.isfinite(encoded.to_numpy(dtype=float)).all():
        raise ValueError("SHAP encoded input contains non-finite values.")

    return encoded.to_numpy(dtype=float)


def decode_shap_input(data, category_to_code, code_to_category):
    """
    Decode SHAP's numeric masked matrix into original model input values.

    Independent masking replaces each feature with values from actual
    background rows. Therefore categorical codes should remain valid
    observed integer IDs rather than interpolated category values.
    """

    values = np.asarray(data, dtype=float)

    if values.ndim == 1:
        values = values.reshape(1, -1)

    if values.ndim != 2 or values.shape[1] != len(EXPECTED_FEATURES):
        raise ValueError(
            "Unexpected SHAP model input shape: "
            f"{values.shape}; expected (*, 18)."
        )

    decoded = pd.DataFrame(
        index=range(values.shape[0]),
        columns=EXPECTED_FEATURES,
    )

    feature_positions = {
        feature: index
        for index, feature in enumerate(EXPECTED_FEATURES)
    }

    for feature in NUMERIC_FEATURES:
        position = feature_positions[feature]
        decoded[feature] = values[:, position]

    for feature in CATEGORICAL_FEATURES:
        position = feature_positions[feature]
        valid_codes = code_to_category[feature]
        decoded_values = []

        for raw_code in values[:, position]:
            code = int(round(float(raw_code)))

            if not np.isclose(raw_code, code, atol=1e-8):
                raise ValueError(
                    f"SHAP generated a non-integer category code "
                    f"for {feature}: {raw_code}"
                )

            if code not in valid_codes:
                raise ValueError(
                    f"SHAP generated unknown category code {code} "
                    f"for {feature}."
                )

            decoded_values.append(valid_codes[code])

        decoded[feature] = decoded_values

    for feature in NUMERIC_FEATURES:
        decoded[feature] = pd.to_numeric(
            decoded[feature],
            errors="raise",
        )

    return decoded.loc[:, EXPECTED_FEATURES]


def make_success_probability_predictor(
    model,
    category_to_code,
    code_to_category,
):
    """Return a SHAP callable that predicts class-1 probability."""

    def predict_success_probability(encoded_data):
        model_input = decode_shap_input(
            encoded_data,
            category_to_code,
            code_to_category,
        )

        probabilities = model.predict_proba(model_input)

        # validate_model_schema verifies classifier classes are [0, 1].
        return probabilities[:, 1]

    return predict_success_probability


# --------------------------------------------------
# 3. INDIVIDUAL STUDENT EXPLANATION
# --------------------------------------------------

def explain_student(
    row_index,
    X,
    X_profile,
    y,
    model,
    shap_result,
    output_dir,
):
    """Generate an individual student's probability-scale SHAP report."""

    print("\n" + "=" * 60)
    print(f"EXPLAINING STUDENT ROW: {row_index}")
    print("=" * 60)

    student = X.loc[[row_index]].copy()
    student_profile = X_profile.loc[row_index]
    actual_label = int(y.loc[row_index])

    probability = float(model.predict_proba(student)[0, 1])
    predicted_class = int(probability >= THRESHOLD)

    shap_values = np.asarray(shap_result.values, dtype=float)

    if shap_values.ndim == 2:
        student_shap_values = shap_values[0]
    elif shap_values.ndim == 1:
        student_shap_values = shap_values
    else:
        raise ValueError(
            f"Unexpected SHAP value dimensions: {shap_values.shape}"
        )

    if len(student_shap_values) != len(EXPECTED_FEATURES):
        raise ValueError(
            "SHAP output does not contain exactly 18 feature contributions."
        )

    base_values = np.asarray(
        shap_result.base_values,
        dtype=float,
    ).reshape(-1)

    if base_values.size != 1:
        raise ValueError(
            "Expected one SHAP base value for the success-probability output."
        )

    base_value = float(base_values[0])

    if not np.isfinite(student_shap_values).all():
        raise ValueError("SHAP values contain non-finite numbers.")

    # --------------------------------------------------
    # SHAP RECONSTRUCTION CHECK — PROBABILITY SCALE
    # --------------------------------------------------

    reconstructed_probability = (
        base_value + float(student_shap_values.sum())
    )

    reconstruction_error = abs(
        probability - reconstructed_probability
    )

    if not np.isfinite(reconstruction_error):
        raise ValueError("SHAP reconstruction error is non-finite.")

    if reconstruction_error > RECONSTRUCTION_TOLERANCE:
        raise AssertionError(
            f"SHAP probability reconstruction failed for row {row_index}. "
            f"Model probability={probability:.8f}, "
            f"reconstructed={reconstructed_probability:.8f}, "
            f"error={reconstruction_error:.8f}. "
            "Increase PERMUTATION_COUNT and retry if this is sampling error."
        )

    original_contributions = pd.DataFrame(
        {
            "feature": EXPECTED_FEATURES,
            "shap_contribution": student_shap_values,
        }
    )

    original_contributions["absolute_contribution"] = (
        original_contributions["shap_contribution"].abs()
    )

    original_contributions = original_contributions.sort_values(
        "absolute_contribution",
        ascending=False,
    ).reset_index(drop=True)

    positive_contributions = (
        original_contributions[
            original_contributions["shap_contribution"] > 0
        ]
        .sort_values("shap_contribution", ascending=False)
        .head(5)
    )

    negative_contributions = (
        original_contributions[
            original_contributions["shap_contribution"] < 0
        ]
        .sort_values("shap_contribution", ascending=True)
        .head(5)
    )

    # --------------------------------------------------
    # DISPLAY RESULTS
    # --------------------------------------------------

    print(f"Actual synthetic label:        {actual_label}")
    print(f"Predicted class:               {predicted_class}")
    print(f"Predicted success probability: {probability:.4f}")
    print(f"SHAP base value:               {base_value:.6f}")
    print(f"Reconstructed probability:     {reconstructed_probability:.6f}")
    print(f"Reconstruction error:          {reconstruction_error:.2e}")

    print("\nPredictive features explained:", len(original_contributions))
    print("Excluded profile fields:", EXCLUDED_PROFILE_FEATURES)

    print("\nTop positive contributions (increase success probability):")
    if positive_contributions.empty:
        print("No positive contributions.")
    else:
        print(
            positive_contributions[
                ["feature", "shap_contribution"]
            ].to_string(index=False)
        )

    print("\nTop negative contributions (decrease success probability):")
    if negative_contributions.empty:
        print("No negative contributions.")
    else:
        print(
            negative_contributions[
                ["feature", "shap_contribution"]
            ].to_string(index=False)
        )

    # --------------------------------------------------
    # SAVE JSON REPORT
    # --------------------------------------------------

    predictive_student_values = {
        str(column): json_safe(student.iloc[0][column])
        for column in EXPECTED_FEATURES
    }

    non_predictive_profile_values = {
        feature: json_safe(student_profile[feature])
        for feature in EXCLUDED_PROFILE_FEATURES
    }

    report = {
        "student_row_index": int(row_index),
        "actual_synthetic_label": actual_label,
        "predicted_class": predicted_class,
        "predicted_success_probability": probability,
        "classification_threshold": THRESHOLD,
        "shap_output": "Internship_Success=1 probability",
        "shap_method": (
            "Permutation SHAP on numeric feature representation; "
            "categorical codes decoded to observed values before prediction"
        ),
        "shap_base_value_probability": base_value,
        "shap_reconstructed_probability": reconstructed_probability,
        "shap_reconstruction_error": reconstruction_error,
        "model_feature_count": len(EXPECTED_FEATURES),
        "original_student_features": predictive_student_values,
        "non_predictive_profile_fields": non_predictive_profile_values,
        "excluded_profile_features": EXCLUDED_PROFILE_FEATURES,
        "positive_contributions": [
            {
                "feature": row["feature"],
                "contribution": float(row["shap_contribution"]),
            }
            for _, row in positive_contributions.iterrows()
        ],
        "negative_contributions": [
            {
                "feature": row["feature"],
                "contribution": float(row["shap_contribution"]),
            }
            for _, row in negative_contributions.iterrows()
        ],
        "all_original_feature_contributions": [
            {
                "feature": row["feature"],
                "contribution": float(row["shap_contribution"]),
            }
            for _, row in original_contributions.iterrows()
        ],
        "interpretation_note": (
            "SHAP contributions explain this model's predicted "
            "Internship_Success=1 probability. Positive values increase "
            "and negative values decrease that probability relative to "
            "the explainer baseline. These are model attributions, not "
            "causal effects. Categorical variables are masked as whole "
            "features using observed category IDs and decoded before "
            "prediction. The target labels are synthetic and do not "
            "establish real-world recruiter behavior. Graduation Year, "
            "Department, Diploma Percentage, and Has Diploma are retained "
            "as profile information but excluded from prediction and SHAP."
        ),
    }

    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / f"student_{row_index}_explanation.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    
    # --------------------------------------------------
    # GENERATE CUSTOM WATERFALL PLOT
    # --------------------------------------------------

    from textwrap import shorten

    # Short labels for better readability in the chart.
    # Full original feature names remain unchanged in the JSON report.
    DISPLAY_LABELS = {
        "CGPA": "CGPA",
        "10th Percentage": "10th Percentage",
        "12th Percentage": "12th Percentage",
        "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)": "Core CS Fundamentals",
        "English Communication & Technical Explanation Confidence": "English Communication",
        "Quantitative Aptitude & Logical Reasoning Preparedness": "Quantitative Aptitude",
        "Primary Target Roles": "Target Roles",
        "Active Backlogs": "Active Backlogs",
        "Highest Contest Rating / Competitive Programming Level": "Contest Rating",
        "Number of Hackathons or Coding Competitions Participated In": "Hackathons Participated",
        "Hackathon / Technical Competition Wins or Finalist Finishes": "Hackathon Wins",
        "GitHub Activity & Version Control Usage": "GitHub Activity",
        "Number of Completed Technical Projects on Resume": "Completed Projects",
        "Highest Complexity Level of Your Best Project": "Project Complexity",
        "Number of Relevant Technical Certifications Completed": "Certifications",
        "Prior Mini-Internship / Industrial Training / Research Internship": "Prior Internship",
        "Number of Mock Interviews Taken": "Mock Interviews",
        "Position of Responsibility": "Position of Responsibility",
    }

    # Sort contributions by absolute importance.
    sorted_indices = np.argsort(
        np.abs(student_shap_values)
    )[::-1]

    sorted_values = student_shap_values[sorted_indices]

    sorted_features = [
        EXPECTED_FEATURES[index]
        for index in sorted_indices
    ]

    sorted_labels = [
        DISPLAY_LABELS.get(
            feature,
            shorten(feature, width=28, placeholder="...")
        )
        for feature in sorted_features
    ]

    # Calculate cumulative probability movement.
    cumulative_values = [base_value]

    for contribution in sorted_values:
        cumulative_values.append(
            cumulative_values[-1] + contribution
        )

    # Verify that the final waterfall position matches prediction.
    waterfall_final_value = cumulative_values[-1]

    if not np.isclose(
        waterfall_final_value,
        probability,
        atol=RECONSTRUCTION_TOLERANCE,
    ):
        raise AssertionError(
            "Custom waterfall does not match predicted probability."
        )

    # Create a large figure with sufficient room for labels.
    fig, ax = plt.subplots(
        figsize=(16, 10),
        layout="constrained",
    )

    y_positions = np.arange(len(sorted_values))

    positive_color = "#16A34A"
    negative_color = "#DC2626"

    # Draw each contribution as a floating horizontal bar.
    for position, contribution in enumerate(sorted_values):

        start = cumulative_values[position]
        end = cumulative_values[position + 1]

        color = (
            positive_color
            if contribution >= 0
            else negative_color
        )

        left = min(start, end)
        width = abs(contribution)

        ax.barh(
            position,
            width,
            left=left,
            height=0.62,
            color=color,
            edgecolor="white",
            linewidth=0.8,
            alpha=0.90,
            zorder=3,
        )

        # Connector showing the cumulative probability before
        # the next feature contribution.
        if position < len(sorted_values) - 1:
            ax.plot(
                [end, end],
                [position + 0.31, position + 0.69],
                color="gray",
                linewidth=0.9,
                linestyle="--",
                alpha=0.65,
                zorder=2,
            )

        # Display contribution with three decimal places.
        label_offset = 0.008

        if contribution >= 0:
            ax.text(
                end + label_offset,
                position,
                f"+{contribution:.3f}",
                va="center",
                ha="left",
                fontsize=9,
                fontweight="semibold",
            )
        else:
            ax.text(
                end - label_offset,
                position,
                f"{contribution:.3f}",
                va="center",
                ha="right",
                fontsize=9,
                fontweight="semibold",
            )

    # Baseline and final prediction reference lines.
    ax.axvline(
        base_value,
        color="#2563EB",
        linestyle="--",
        linewidth=1.8,
        label=f"Baseline: {base_value:.3%}",
        zorder=1,
    )

    ax.axvline(
        probability,
        color="#7C3AED",
        linestyle="-.",
        linewidth=1.8,
        label=f"Prediction: {probability:.3%}",
        zorder=1,
    )

    # Feature labels.
    ax.set_yticks(y_positions)
    ax.set_yticklabels(
        sorted_labels,
        fontsize=10,
    )

    ax.invert_yaxis()

    # Axis formatting.
    ax.set_xlabel(
        "Internship Success Probability",
        fontsize=11,
        fontweight="semibold",
        labelpad=12,
    )

    ax.set_ylabel(
        "Student Profile Features",
        fontsize=11,
        fontweight="semibold",
        labelpad=12,
    )

    ax.set_xlim(0, 1)
    ax.set_xticks(np.arange(0, 1.01, 0.10))
    ax.set_xticklabels(
        [f"{value:.0%}" for value in np.arange(0, 1.01, 0.10)]
    )

    ax.grid(
        axis="x",
        linestyle=":",
        alpha=0.35,
        zorder=0,
    )

    ax.set_axisbelow(True)

    # Title and prediction information.
    prediction_label = (
        "SUCCESS"
        if predicted_class == 1
        else "NOT SUCCESSFUL"
    )

    fig.suptitle(
        f"Student {row_index} — SHAP Feature Contributions",
        fontsize=16,
        fontweight="bold",
    )

    ax.set_title(
        f"Predicted Outcome: {prediction_label} | "
        f"Success Probability: {probability:.2%} | "
        f"Baseline: {base_value:.2%}",
        fontsize=11,
        pad=16,
    )

    # Legend.
    from matplotlib.patches import Patch

    legend_handles = [
        Patch(
            facecolor=positive_color,
            label="Increases success probability",
        ),
        Patch(
            facecolor=negative_color,
            label="Decreases success probability",
        ),
    ]

    ax.legend(
        handles=legend_handles + [
            plt.Line2D(
                [0],
                [0],
                color="#2563EB",
                linestyle="--",
                label=f"Baseline: {base_value:.2%}",
            ),
            plt.Line2D(
                [0],
                [0],
                color="#7C3AED",
                linestyle="-.",
                label=f"Prediction: {probability:.2%}",
            ),
        ],
        loc="lower right",
        fontsize=9,
        frameon=True,
    )

    # Save the plot.
    plot_path = output_dir / f"student_{row_index}_waterfall.png"

    fig.savefig(
        plot_path,
        dpi=200,
        bbox_inches="tight",
        facecolor="white",
    )

    plt.close(fig)

    print("\nSaved files:")
    print("JSON:", json_path)
    print("Plot:", plot_path)


# --------------------------------------------------
# 4. MAIN
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate individual student SHAP explanations."
    )

    parser.add_argument(
        "--row-index",
        type=int,
        default=None,
        help="Explain a specific original dataset row from the test set.",
    )

    args = parser.parse_args()

    print("\n========== INDIVIDUAL STUDENT EXPLAINABILITY ==========\n")

    validate_feature_configuration()

    if not DATA_PATH.exists():
        raise FileNotFoundError(DATA_PATH)

    if not MODEL_PATH.exists():
        raise FileNotFoundError(MODEL_PATH)

    # --------------------------------------------------
    # LOAD DATASET
    # --------------------------------------------------

    df = pd.read_csv(
        DATA_PATH,
        keep_default_na=False,
    )

    if TARGET not in df.columns:
        raise ValueError(f"Dataset target column is missing: {TARGET}")

    expected_dataset_columns = (
        set(EXPECTED_FEATURES)
        | set(EXCLUDED_PROFILE_FEATURES)
        | {TARGET}
    )

    if set(df.columns) != expected_dataset_columns:
        raise ValueError(
            "Dataset schema mismatch.\n"
            f"Missing: {sorted(expected_dataset_columns - set(df.columns))}\n"
            f"Unexpected: {sorted(set(df.columns) - expected_dataset_columns)}"
        )

    X_profile = df.drop(columns=[TARGET]).copy()
    X = X_profile.loc[:, EXPECTED_FEATURES].copy()

    for feature in NUMERIC_FEATURES:
        X[feature] = pd.to_numeric(X[feature], errors="raise")

    y = pd.to_numeric(
        df[TARGET],
        errors="raise",
    ).astype(int)

    if set(y.unique()) != {0, 1}:
        raise ValueError("Target must contain only binary values 0 and 1.")

    # --------------------------------------------------
    # LOAD AND VERIFY MODEL
    # --------------------------------------------------

    model = joblib.load(MODEL_PATH)
    classifier = validate_model_schema(model)

    print("Dataset shape:", df.shape)
    print("Dataset predictor columns:", df.shape[1] - 1)
    print("Student profile fields:", X_profile.shape[1])
    print("Model input features:", X.shape[1])
    print("Excluded profile fields:", EXCLUDED_PROFILE_FEATURES)
    print("Classifier:", type(classifier).__name__)

    # --------------------------------------------------
    # REPRODUCE TRAIN/TEST SPLIT
    # --------------------------------------------------

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    print("\nTraining rows:", len(X_train))
    print("Testing rows:", len(X_test))

    # --------------------------------------------------
    # BUILD NUMERIC REPRESENTATION FOR SHAP
    # --------------------------------------------------

    category_to_code, code_to_category = build_category_maps(X_train)

    background_size = min(BACKGROUND_SIZE, len(X_train))

    background = X_train.sample(
        n=background_size,
        random_state=RANDOM_STATE,
    ).copy()

    background_encoded = encode_for_shap(
        background,
        category_to_code,
    )

    masker = shap.maskers.Independent(background_encoded)

    success_probability_predictor = make_success_probability_predictor(
        model,
        category_to_code,
        code_to_category,
    )

    print("\nSHAP background rows:", background_size)
    print("SHAP input features:", len(EXPECTED_FEATURES))
    print("Categorical features encoded for masking:", len(CATEGORICAL_FEATURES))
    print("Permutation count:", PERMUTATION_COUNT)
    print("Creating permutation SHAP explainer...")

    explainer = shap.Explainer(
        success_probability_predictor,
        masker,
        algorithm="permutation",
        feature_names=EXPECTED_FEATURES,
    )

    max_evals = (
        (2 * len(EXPECTED_FEATURES) + 1)
        * PERMUTATION_COUNT
    )

    print("SHAP maximum evaluations per student:", max_evals)

    # --------------------------------------------------
    # SELECT STUDENT ROWS
    # --------------------------------------------------

    if args.row_index is not None:
        if args.row_index not in X_test.index:
            raise ValueError(
                "The supplied row index is not part of the "
                "held-out test set. Choose a test-set row."
            )

        selected_indices = [args.row_index]

    else:
        positive_indices = X_test.index[y_test == 1]
        negative_indices = X_test.index[y_test == 0]

        if len(positive_indices) == 0 or len(negative_indices) == 0:
            raise ValueError(
                "Could not find both target classes in the test set."
            )

        selected_indices = [
            int(positive_indices[0]),
            int(negative_indices[0]),
        ]

    print("\nSelected dataset row indices:", selected_indices)

    # --------------------------------------------------
    # GENERATE EXPLANATIONS
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    for row_index in selected_indices:
        student = X.loc[[row_index]]

        student_encoded = encode_for_shap(
            student,
            category_to_code,
        )

        shap_result = explainer(
            student_encoded,
            max_evals=max_evals,
        )

        # Restore original feature labels and observed values for display.
        shap_result.feature_names = EXPECTED_FEATURES

        explain_student(
            row_index=row_index,
            X=X,
            X_profile=X_profile,
            y=y,
            model=model,
            shap_result=shap_result,
            output_dir=OUTPUT_DIR,
        )

    print("\n" + "=" * 60)
    print("INDIVIDUAL SHAP EXPLANATIONS COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
