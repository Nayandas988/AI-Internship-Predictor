
"""
Reusable preprocessing pipeline for the
AI-Based Internship Success Predictor.

Uses exactly 18 predictive features:
6 numeric + 12 categorical.
"""

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


TARGET_COLUMN = "Internship_Success"

# 6 numeric predictive features.
NUMERIC_FEATURES = [
    "CGPA",
    "10th Percentage",
    "12th Percentage",
    "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
    "English Communication & Technical Explanation Confidence",
    "Quantitative Aptitude & Logical Reasoning Preparedness",
]

# 12 categorical predictive features.
CATEGORICAL_FEATURES = [
    "Primary Target Roles",
    "Active Backlogs",
    "Highest Contest Rating / Competitive Programming Level",
    "Number of Hackathons or Coding Competitions Participated In",
    "Hackathon / Technical Competition Wins or Finalist Finishes",
    "GitHub Activity & Version Control Usage",
    "Number of Completed Technical Projects on Resume",
    "Highest Complexity Level of Your Best Project",
    "Number of Relevant Technical Certifications Completed",
    "Prior Mini-Internship / Industrial Training / Research Internship",
    "Number of Mock Interviews Taken",
    "Position of Responsibility",
]

# Canonical ordered model input schema.
EXPECTED_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def build_preprocessor():
    """
    Build the model preprocessing transformer.

    Numerical:
        Median imputation + Standard Scaling.

    Categorical:
        Most-frequent imputation + One-Hot Encoding.
    """

    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "encoder",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=True,
                ),
            ),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numeric",
                numeric_pipeline,
                NUMERIC_FEATURES,
            ),
            (
                "categorical",
                categorical_pipeline,
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )

    return preprocessor


# """
# Reusable preprocessing pipeline for the
# AI-Based Internship Success Predictor.

# The student profile may contain diploma information,
# but diploma fields are excluded from model training
# and prediction.
# """

# from sklearn.compose import ColumnTransformer
# from sklearn.impute import SimpleImputer
# from sklearn.pipeline import Pipeline
# from sklearn.preprocessing import OneHotEncoder, StandardScaler


# TARGET_COLUMN = "Internship_Success"

# # 7 numeric predictive features.
# NUMERIC_FEATURES = [
#     "Graduation Year",
#     "CGPA",
#     "10th Percentage",
#     "12th Percentage",
#     "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
#     "English Communication & Technical Explanation Confidence",
#     "Quantitative Aptitude & Logical Reasoning Preparedness",
# ]

# # 13 categorical predictive features.
# CATEGORICAL_FEATURES = [
#     "Department",
#     "Primary Target Roles",
#     "Active Backlogs",
#     "Highest Contest Rating / Competitive Programming Level",
#     "Number of Hackathons or Coding Competitions Participated In",
#     "Hackathon / Technical Competition Wins or Finalist Finishes",
#     "GitHub Activity & Version Control Usage",
#     "Number of Completed Technical Projects on Resume",
#     "Highest Complexity Level of Your Best Project",
#     "Number of Relevant Technical Certifications Completed",
#     "Prior Mini-Internship / Industrial Training / Research Internship",
#     "Number of Mock Interviews Taken",
#     "Position of Responsibility",
# ]

# # Canonical ordered model input schema.
# EXPECTED_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


# def build_preprocessor():
#     """
#     Build the model preprocessing transformer.

#     Numerical:
#         Median imputation + Standard Scaling.

#     Categorical:
#         Most-frequent imputation + One-Hot Encoding.

#     The literal category 'None' is preserved as a
#     valid category. It is not treated as missing.
#     """

#     numeric_pipeline = Pipeline(
#         steps=[
#             ("imputer", SimpleImputer(strategy="median")),
#             ("scaler", StandardScaler()),
#         ]
#     )

#     categorical_pipeline = Pipeline(
#         steps=[
#             ("imputer", SimpleImputer(strategy="most_frequent")),
#             (
#                 "encoder",
#                 OneHotEncoder(
#                     handle_unknown="ignore",
#                     sparse_output=True,
#                 ),
#             ),
#         ]
#     )

#     preprocessor = ColumnTransformer(
#         transformers=[
#             (
#                 "numeric",
#                 numeric_pipeline,
#                 NUMERIC_FEATURES,
#             ),
#             (
#                 "categorical",
#                 categorical_pipeline,
#                 CATEGORICAL_FEATURES,
#             ),
#         ],
#         remainder="drop",
#         verbose_feature_names_out=False,
#     )

#     return preprocessor
