
import pandas as pd
import numpy as np
import pytest
import re

from ml.prediction_service import (
    EXPECTED_FEATURES,
    predict_student,
    validate_student_input,
    get_service_status,
    aggregate_shap_contributions,
)


PROJECT_ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)


@pytest.fixture(scope="module")
def sample_student():
    df = pd.read_csv(DATA_PATH, keep_default_na=False)

    # Select only the current 18 model features.
    X = df.loc[:, EXPECTED_FEATURES]

    return X.iloc[0].to_dict()


def test_valid_student_input(sample_student):
    validated = validate_student_input(sample_student)

    assert validated.shape == (1, 18)
    assert list(validated.columns) == EXPECTED_FEATURES


def test_missing_field_rejected(sample_student):
    invalid = sample_student.copy()
    invalid.pop("CGPA")

    with pytest.raises(ValueError, match="Missing fields"):
        validate_student_input(invalid)


def test_extra_field_rejected(sample_student):
    invalid = sample_student.copy()
    invalid["Unknown Feature"] = "test"

    with pytest.raises(ValueError, match="Unexpected fields"):
        validate_student_input(invalid)


def test_invalid_cgpa_rejected(sample_student):
    invalid = sample_student.copy()
    invalid["CGPA"] = 15

    with pytest.raises(ValueError, match="CGPA"):
        validate_student_input(invalid)


@pytest.mark.parametrize(
    ("feature", "value"),
    [
        ("CGPA", 4),
        ("CGPA", 11),
        ("10th Percentage", 39),
        ("10th Percentage", 101),
        ("12th Percentage", 34),
        ("12th Percentage", 101),
        ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", 1),
        ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", 6),
        ("English Communication & Technical Explanation Confidence", 0),
        ("English Communication & Technical Explanation Confidence", 6),
        ("Quantitative Aptitude & Logical Reasoning Preparedness", 0),
        ("Quantitative Aptitude & Logical Reasoning Preparedness", 6),
    ],
)
def test_numeric_feature_out_of_range_rejected(
    sample_student, feature, value
):
    invalid = sample_student.copy()
    invalid[feature] = value

    with pytest.raises(ValueError, match=re.escape(feature)):
        validate_student_input(invalid)


@pytest.mark.parametrize(
    "feature",
    [
        "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
        "English Communication & Technical Explanation Confidence",
        "Quantitative Aptitude & Logical Reasoning Preparedness",
    ],
)
def test_integer_features_reject_fractional_values(
    sample_student, feature
):
    invalid = sample_student.copy()
    invalid[feature] = 2.5

    with pytest.raises(ValueError, match="integer"):
        validate_student_input(invalid)


@pytest.mark.parametrize(
    ("feature", "value"),
    [
        ("CGPA", "8.5"),
        ("10th Percentage", "85"),
        ("12th Percentage", "80"),
    ],
)
def test_numeric_strings_rejected(sample_student, feature, value):
    invalid = sample_student.copy()
    invalid[feature] = value

    with pytest.raises(ValueError, match="numeric"):
        validate_student_input(invalid)


def test_boolean_numeric_value_rejected(sample_student):
    invalid = sample_student.copy()
    invalid["CGPA"] = True

    with pytest.raises(ValueError, match="boolean"):
        validate_student_input(invalid)


def test_unknown_category_allowed_by_input_validator(sample_student):
    invalid = sample_student.copy()
    invalid["Primary Target Roles"] = "Unseen_Test_Role"

    validated = validate_student_input(invalid)

    assert validated.iloc[0]["Primary Target Roles"] == "Unseen_Test_Role"


def test_prediction_without_explanation(sample_student):
    result = predict_student(
        sample_student,
        include_explanation=False,
    )

    assert result["predicted_class"] in (0, 1)

    assert 0 <= result["internship_success_probability"] <= 1
    assert 0 <= result["internship_failure_probability"] <= 1

    assert abs(
        result["internship_success_probability"]
        + result["internship_failure_probability"]
        - 1
    ) < 1e-7

    assert result["explanation"] is None


def test_prediction_with_shap_explanation(sample_student):
    result = predict_student(
        sample_student,
        include_explanation=True,
    )

    explanation = result["explanation"]

    assert explanation is not None

    assert len(
        explanation["all_feature_contributions"]
    ) == 18

    assert explanation["reconstruction_error"] < 1e-3


def test_service_status():
    status = get_service_status()

    assert status["status"] == "ready"
    assert status["model_loaded"] is True
    assert status["shap_initialized"] in (True, False)
    assert status["model_name"] == "LogisticRegression"
    assert status["feature_count"] == 18
    assert status["numeric_feature_count"] == 6
    assert status["categorical_feature_count"] == 12
    assert status["threshold"] == 0.50


def test_shap_aggregation_rejects_mismatched_lengths():
    with pytest.raises(ValueError, match="exactly one contribution"):
        aggregate_shap_contributions(
            np.array([0.25, 0.50, 0.75])
        )


def test_shap_aggregation_rejects_nan():
    values = np.zeros(18)
    values[0] = np.nan

    with pytest.raises(ValueError, match="non-finite"):
        aggregate_shap_contributions(values)


def test_shap_aggregation_rejects_infinity():
    values = np.zeros(18)
    values[0] = np.inf

    with pytest.raises(ValueError, match="non-finite"):
        aggregate_shap_contributions(values)


def test_shap_aggregation_rejects_multiple_samples():
    with pytest.raises(ValueError, match="exactly one contribution"):
        aggregate_shap_contributions(
            np.zeros((2, 18))
        )


def test_shap_aggregation_accepts_single_row_matrix():
    values = np.zeros((1, 18))
    values[0, 0] = 0.5

    result = aggregate_shap_contributions(values)

    assert len(result) == 18

    cgpa_contribution = next(
        item["contribution"]
        for item in result
        if item["feature"] == "CGPA"
    )

    assert cgpa_contribution == pytest.approx(0.5)


def test_shap_aggregation_preserves_total_contribution():
    values = np.linspace(-0.2, 0.2, 18)

    result = aggregate_shap_contributions(values)

    original_total = float(np.sum(values))
    aggregated_total = sum(
        item["contribution"] for item in result
    )

    assert aggregated_total == pytest.approx(original_total)


def test_shap_aggregation_returns_all_expected_features():
    result = aggregate_shap_contributions(np.zeros(18))

    assert len(result) == 18

    returned_features = {
        item["feature"] for item in result
    }

    assert returned_features == set(EXPECTED_FEATURES)



# import pandas as pd
# import numpy as np
# import pytest
# import re

# from ml.prediction_service import (
#     EXPECTED_FEATURES,
#     predict_student,
#     validate_student_input,
#     get_service_status,
# )

# from ml.prediction_service import aggregate_shap_contributions


# PROJECT_ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]

# DATA_PATH = (
#     PROJECT_ROOT
#     / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
# )


# @pytest.fixture(scope="module")
# def sample_student():

#     df = pd.read_csv(DATA_PATH, keep_default_na=False)

#     X = df.drop(columns=["Internship_Success"])

#     return X.iloc[0].to_dict()


# def test_valid_student_input(sample_student):

#     validated = validate_student_input(sample_student)

#     assert validated.shape == (1, 20)
#     assert list(validated.columns) == EXPECTED_FEATURES


# def test_missing_field_rejected(sample_student):

#     invalid = sample_student.copy()
#     invalid.pop("CGPA")

#     with pytest.raises(ValueError, match="Missing fields"):
#         validate_student_input(invalid)


# def test_extra_field_rejected(sample_student):

#     invalid = sample_student.copy()
#     invalid["Unknown Feature"] = "test"

#     with pytest.raises(ValueError, match="Unexpected fields"):
#         validate_student_input(invalid)


# def test_invalid_cgpa_rejected(sample_student):

#     invalid = sample_student.copy()
#     invalid["CGPA"] = 15

#     with pytest.raises(ValueError, match="CGPA"):
#         validate_student_input(invalid)


# @pytest.mark.parametrize(
#     ("feature", "value"),
#     [
#         ("Graduation Year", 2020),
#         ("Graduation Year", 2028),
#         ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", 1),
#         ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", 6),
#         ("English Communication & Technical Explanation Confidence", 0),
#         ("English Communication & Technical Explanation Confidence", 6),
#         ("Quantitative Aptitude & Logical Reasoning Preparedness", 0),
#         ("Quantitative Aptitude & Logical Reasoning Preparedness", 6),
#     ],
# )
# def test_numeric_feature_out_of_range_rejected(
#     sample_student, feature, value
# ):
#     invalid = sample_student.copy()
#     invalid[feature] = value

#     # with pytest.raises(ValueError, match=feature):
#     #     validate_student_input(invalid)

#     with pytest.raises(ValueError, match=re.escape(feature)):
#         validate_student_input(invalid)

# @pytest.mark.parametrize(
#     "feature",
#     [
#         "Graduation Year",
#         "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
#         "English Communication & Technical Explanation Confidence",
#         "Quantitative Aptitude & Logical Reasoning Preparedness",
#         "Has Diploma",
#     ],
# )
# def test_integer_features_reject_fractional_values(
#     sample_student, feature
# ):
#     invalid = sample_student.copy()
#     invalid[feature] = 2.5

#     with pytest.raises(ValueError, match="integer"):
#         validate_student_input(invalid)


# @pytest.mark.parametrize(
#     ("feature", "value"),
#     [
#         ("CGPA", "8.5"),
#         ("Graduation Year", "2025"),
#     ],
# )
# def test_numeric_strings_rejected(sample_student, feature, value):
#     invalid = sample_student.copy()
#     invalid[feature] = value

#     with pytest.raises(ValueError, match="numeric"):
#         validate_student_input(invalid)


# def test_boolean_numeric_value_rejected(sample_student):
#     invalid = sample_student.copy()
#     invalid["CGPA"] = True

#     with pytest.raises(ValueError, match="boolean"):
#         validate_student_input(invalid)


# def test_unknown_category_allowed(sample_student):

#     invalid = sample_student.copy()
#     invalid["Department"] = "Unseen_Test_Department"

#     validated = validate_student_input(invalid)

#     assert validated.iloc[0]["Department"] == "Unseen_Test_Department"


# def test_prediction_without_explanation(sample_student):

#     result = predict_student(
#         sample_student,
#         include_explanation=False
#     )

#     assert result["predicted_class"] in (0, 1)

#     assert 0 <= result["internship_success_probability"] <= 1
#     assert 0 <= result["internship_failure_probability"] <= 1

#     assert abs(
#         result["internship_success_probability"]
#         + result["internship_failure_probability"]
#         - 1
#     ) < 1e-7

#     assert result["explanation"] is None


# def test_prediction_with_shap_explanation(sample_student):

#     result = predict_student(
#         sample_student,
#         include_explanation=True
#     )

#     explanation = result["explanation"]

#     assert explanation is not None

#     assert len(
#         explanation["all_feature_contributions"]
#     ) == 20

#     assert (
#         explanation["reconstruction_error"] < 1e-5
#     )


# def test_service_status():

#     status = get_service_status()

#     assert status["status"] == "ready"
#     assert status["model_loaded"] is True
#     assert status["shap_initialized"] in (True, False)
#     assert status["model_name"] == "Logistic Regression"
#     assert status["feature_count"] == 20
#     assert status["threshold"] == 0.50


# def test_shap_aggregation_rejects_mismatched_lengths(monkeypatch):
#     import ml.prediction_service as service

#     monkeypatch.setattr(
#         service,
#         "_encoded_feature_names",
#         ["CGPA", "Department_CSE"],
#     )

#     with pytest.raises(ValueError, match="count does not match"):
#         aggregate_shap_contributions(np.array([0.25]))


# def test_shap_aggregation_rejects_nan(monkeypatch):
#     import ml.prediction_service as service

#     monkeypatch.setattr(
#         service,
#         "_encoded_feature_names",
#         ["CGPA"],
#     )

#     with pytest.raises(ValueError, match="non-finite"):
#         aggregate_shap_contributions(np.array([np.nan]))


# def test_shap_aggregation_rejects_infinity(monkeypatch):
#     import ml.prediction_service as service

#     monkeypatch.setattr(
#         service,
#         "_encoded_feature_names",
#         ["CGPA"],
#     )

#     with pytest.raises(ValueError, match="non-finite"):
#         aggregate_shap_contributions(np.array([np.inf]))


# def test_shap_aggregation_rejects_multiple_samples(monkeypatch):
#     import ml.prediction_service as service

#     monkeypatch.setattr(
#         service,
#         "_encoded_feature_names",
#         ["CGPA", "Department_CSE"],
#     )

#     with pytest.raises(ValueError, match="exactly one sample"):
#         aggregate_shap_contributions(
#             np.array([[0.1, 0.2], [0.3, 0.4]])
#         )


# def test_shap_aggregation_accepts_single_row_matrix(monkeypatch):
#     import ml.prediction_service as service

#     monkeypatch.setattr(
#         service,
#         "_encoded_feature_names",
#         ["CGPA"],
#     )

#     result = aggregate_shap_contributions(
#         np.array([[0.5]])
#     )

#     cgpa_contribution = next(
#         item["contribution"]
#         for item in result
#         if item["feature"] == "CGPA"
#     )

#     assert cgpa_contribution == pytest.approx(0.5)


# def test_shap_aggregation_rejects_duplicate_feature_names(monkeypatch):
#     import ml.prediction_service as service

#     monkeypatch.setattr(
#         service,
#         "_encoded_feature_names",
#         ["CGPA", "CGPA"],
#     )

#     with pytest.raises(ValueError, match="Duplicate"):
#         aggregate_shap_contributions(
#             np.array([0.1, 0.2])
#         )


# def test_shap_aggregation_preserves_total_contribution(monkeypatch):
#     import ml.prediction_service as service

#     monkeypatch.setattr(
#         service,
#         "_encoded_feature_names",
#         [
#             "CGPA",
#             "Department_CSE",
#             "Department_IT",
#         ],
#     )

#     shap_values = np.array([0.2, 0.3, -0.1])

#     result = aggregate_shap_contributions(shap_values)

#     original_total = float(np.sum(shap_values))
#     aggregated_total = sum(
#         item["contribution"] for item in result
#     )

#     assert aggregated_total == pytest.approx(original_total)
