
import pytest
from pydantic import ValidationError

from app.schemas.prediction import StudentProfile


@pytest.fixture
def valid_student():
    """Return a valid profile containing exactly 18 model features."""

    return {
        "CGPA": 8.5,
        "10th Percentage": 85.0,
        "12th Percentage": 80.0,
        "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)": 4,
        "English Communication & Technical Explanation Confidence": 3,
        "Quantitative Aptitude & Logical Reasoning Preparedness": 4,
        "Primary Target Roles": "Software Development (SDE)",
        "Active Backlogs": "None",
        "Highest Contest Rating / Competitive Programming Level": "None",
        "Number of Hackathons or Coding Competitions Participated In": "None",
        "Hackathon / Technical Competition Wins or Finalist Finishes": "None",
        "GitHub Activity & Version Control Usage": "Moderate",
        "Number of Completed Technical Projects on Resume": "2",
        "Highest Complexity Level of Your Best Project": "Intermediate",
        "Number of Relevant Technical Certifications Completed": "1",
        "Prior Mini-Internship / Industrial Training / Research Internship": "None",
        "Number of Mock Interviews Taken": "2",
        "Position of Responsibility": "None",
    }


# ------------------------------------------------------------
# FEATURE COUNT AND PROFILE STRUCTURE
# ------------------------------------------------------------

def test_valid_student_schema_accepted(valid_student):
    profile = StudentProfile.model_validate(valid_student)

    assert profile.cgpa == 8.5
    assert profile.twelfth_percentage == 80.0
    assert profile.active_backlogs == "None"

    assert len(profile.model_dump(by_alias=True)) == 18


@pytest.mark.parametrize(
    "removed_field",
    [
        "Graduation Year",
        "Department",
        "Diploma Percentage",
        "Has Diploma",
    ],
)
def test_removed_profile_fields_rejected(valid_student, removed_field):
    invalid = valid_student.copy()
    invalid[removed_field] = "unexpected value"

    with pytest.raises(ValidationError):
        StudentProfile.model_validate(invalid)


# ------------------------------------------------------------
# NUMERIC RANGE VALIDATION
# ------------------------------------------------------------

@pytest.mark.parametrize(
    ("feature", "value"),
    [
        ("CGPA", 4.9),
        ("CGPA", 10.1),
        ("10th Percentage", 39.9),
        ("10th Percentage", 100.1),
        ("12th Percentage", 34.78),
        ("12th Percentage", 100.1),
        ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", 1),
        ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", 6),
        ("English Communication & Technical Explanation Confidence", 0),
        ("English Communication & Technical Explanation Confidence", 6),
        ("Quantitative Aptitude & Logical Reasoning Preparedness", 0),
        ("Quantitative Aptitude & Logical Reasoning Preparedness", 6),
    ],
)
def test_numeric_out_of_range_rejected(valid_student, feature, value):
    invalid = valid_student.copy()
    invalid[feature] = value

    with pytest.raises(ValidationError):
        StudentProfile.model_validate(invalid)


# ------------------------------------------------------------
# INTEGER FIELD VALIDATION
# ------------------------------------------------------------

@pytest.mark.parametrize(
    ("feature", "value"),
    [
        ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", 3.5),
        ("English Communication & Technical Explanation Confidence", 2.5),
        ("Quantitative Aptitude & Logical Reasoning Preparedness", 4.5),
    ],
)
def test_integer_fields_reject_fractional_values(
    valid_student, feature, value
):
    invalid = valid_student.copy()
    invalid[feature] = value

    with pytest.raises(ValidationError):
        StudentProfile.model_validate(invalid)


# ------------------------------------------------------------
# STRICT NUMERIC VALIDATION
# ------------------------------------------------------------

@pytest.mark.parametrize(
    ("feature", "value"),
    [
        ("CGPA", "8.5"),
        ("10th Percentage", "85.0"),
        ("12th Percentage", "80.0"),
        ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", "4"),
        ("English Communication & Technical Explanation Confidence", "3"),
        ("Quantitative Aptitude & Logical Reasoning Preparedness", "4"),
    ],
)
def test_strict_numeric_fields_reject_strings(
    valid_student, feature, value
):
    invalid = valid_student.copy()
    invalid[feature] = value

    with pytest.raises(ValidationError):
        StudentProfile.model_validate(invalid)


# ------------------------------------------------------------
# CATEGORICAL FIELD VALIDATION
# ------------------------------------------------------------

def test_whitespace_only_categorical_value_rejected(valid_student):
    invalid = valid_student.copy()
    invalid["Primary Target Roles"] = "   "

    with pytest.raises(ValidationError):
        StudentProfile.model_validate(invalid)


def test_categorical_value_is_trimmed(valid_student):
    valid_student["Primary Target Roles"] = (
        "  Software Development (SDE)  "
    )

    profile = StudentProfile.model_validate(valid_student)

    assert profile.primary_target_roles == "Software Development (SDE)"


def test_literal_none_category_is_allowed(valid_student):
    valid_student["Active Backlogs"] = "None"

    profile = StudentProfile.model_validate(valid_student)

    assert profile.active_backlogs == "None"



# import pytest
# from pydantic import ValidationError

# from app.schemas.prediction import StudentProfile


# @pytest.fixture
# def valid_student():
#     return {
#         "Graduation Year": 2025,
#         "CGPA": 8.5,
#         "10th Percentage": 85.0,
#         "12th Percentage": 80.0,
#         "Diploma Percentage": 0.0,
#         "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)": 4,
#         "English Communication & Technical Explanation Confidence": 3,
#         "Quantitative Aptitude & Logical Reasoning Preparedness": 4,
#         "Has Diploma": 0,
#         "Department": "CSE",
#         "Primary Target Roles": "Software Development (SDE)",
#         "Active Backlogs": "None",
#         "Highest Contest Rating / Competitive Programming Level": "None",
#         "Number of Hackathons or Coding Competitions Participated In": "None",
#         "Hackathon / Technical Competition Wins or Finalist Finishes": "None",
#         "GitHub Activity & Version Control Usage": "Moderate",
#         "Number of Completed Technical Projects on Resume": "2",
#         "Highest Complexity Level of Your Best Project": "Intermediate",
#         "Number of Relevant Technical Certifications Completed": "1",
#         "Prior Mini-Internship / Industrial Training / Research Internship": "None",
#         "Number of Mock Interviews Taken": "2",
#         "Position of Responsibility": "None",
#     }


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
#         ("Has Diploma", 2),
#     ],
# )
# def test_numeric_out_of_range_rejected(valid_student, feature, value):
#     invalid = valid_student.copy()
#     invalid[feature] = value

#     with pytest.raises(ValidationError):
#         StudentProfile.model_validate(invalid)


# @pytest.mark.parametrize(
#     ("feature", "value"),
#     [
#         ("Graduation Year", 2025.5),
#         ("Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)", 3.5),
#         ("English Communication & Technical Explanation Confidence", 2.5),
#         ("Quantitative Aptitude & Logical Reasoning Preparedness", 4.5),
#         ("Has Diploma", 0.5),
#     ],
# )
# def test_integer_fields_reject_fractional_values(
#     valid_student, feature, value
# ):
#     invalid = valid_student.copy()
#     invalid[feature] = value

#     with pytest.raises(ValidationError):
#         StudentProfile.model_validate(invalid)


# @pytest.mark.parametrize(
#     ("feature", "value"),
#     [
#         ("CGPA", "8.5"),
#         ("Graduation Year", "2025"),
#     ],
# )
# def test_strict_numeric_fields_reject_strings(
#     valid_student, feature, value
# ):
#     invalid = valid_student.copy()
#     invalid[feature] = value

#     with pytest.raises(ValidationError):
#         StudentProfile.model_validate(invalid)


# def test_valid_student_schema_accepted(valid_student):
#     profile = StudentProfile.model_validate(valid_student)

#     assert profile.graduation_year == 2025
#     assert profile.cgpa == 8.5



# def test_whitespace_only_categorical_value_rejected(valid_student):
#     invalid = valid_student.copy()
#     invalid["Department"] = "   "

#     with pytest.raises(ValidationError):
#         StudentProfile.model_validate(invalid)


# def test_categorical_value_is_trimmed(valid_student):
#     valid_student["Department"] = "  CSE  "

#     profile = StudentProfile.model_validate(valid_student)

#     assert profile.department == "CSE"


# def test_literal_none_category_is_allowed(valid_student):
#     valid_student["Active Backlogs"] = "None"

#     profile = StudentProfile.model_validate(valid_student)

#     assert profile.active_backlogs == "None"


# def test_diploma_percentage_must_be_zero_without_diploma(valid_student):
#     invalid = valid_student.copy()
#     invalid["Has Diploma"] = 0
#     invalid["Diploma Percentage"] = 75.0

#     with pytest.raises(ValidationError, match="Diploma Percentage"):
#         StudentProfile.model_validate(invalid)


# def test_diploma_percentage_must_be_positive_with_diploma(valid_student):
#     invalid = valid_student.copy()
#     invalid["Has Diploma"] = 1
#     invalid["Diploma Percentage"] = 0.0

#     with pytest.raises(ValidationError, match="Diploma Percentage"):
#         StudentProfile.model_validate(invalid)


# def test_valid_diploma_profile_accepted(valid_student):
#     valid_student["Has Diploma"] = 1
#     valid_student["Diploma Percentage"] = 75.0

#     profile = StudentProfile.model_validate(valid_student)

#     assert profile.has_diploma == 1
#     assert profile.diploma_percentage == 75.0
