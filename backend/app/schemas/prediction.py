
from datetime import datetime
from typing import Literal

# from pydantic import BaseModel, ConfigDict, Field
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

class StudentProfile(BaseModel):
    """Validated student input using the dataset's column names."""

    model_config = ConfigDict(extra="forbid")

    # graduation_year: int = Field(alias="Graduation Year")
    graduation_year: int = Field(
        alias="Graduation Year",
        strict=True,
        ge=2021,
        le=2027,
    )

    cgpa: float = Field(
        alias="CGPA",
        strict=True,
        ge=5.0,
        le=10.0
    )

    tenth_percentage: float = Field(
        alias="10th Percentage",
        strict=True,
        ge=40.0,
        le=100.0
    )

    twelfth_percentage: float = Field(
        alias="12th Percentage",
        strict=True,
        ge=34.79,
        le=100.0
    )

    diploma_percentage: float = Field(
        alias="Diploma Percentage",
        strict=True,
        ge=0.0,
        le=100.0
    )

    # core_cs_fundamentals: int = Field(
    #     alias="Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)"
    # )
    core_cs_fundamentals: int = Field(
        alias="Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
        strict=True,
        ge=2,
        le=5,
    )

    # english_communication: int = Field(
    #     alias="English Communication & Technical Explanation Confidence"
    # )
    english_communication: int = Field(
        alias="English Communication & Technical Explanation Confidence",
        strict=True,
        ge=1,
        le=5,
    )

    # aptitude_preparedness: int = Field(
    #     alias="Quantitative Aptitude & Logical Reasoning Preparedness"
    # )
    aptitude_preparedness: int = Field(
        alias="Quantitative Aptitude & Logical Reasoning Preparedness",
        strict=True,
        ge=1,
        le=5,
    )

    has_diploma: int = Field(
        alias="Has Diploma",
        strict=True,
        ge=0,
        le=1
    )

    department: str = Field(
        alias="Department",
        min_length=1,
        max_length=100,
    )

    primary_target_roles: str = Field(
        alias="Primary Target Roles",
        min_length=1,
        max_length=255,
    )

    active_backlogs: str = Field(
        alias="Active Backlogs",
        min_length=1,
        max_length=50,
    )

    contest_rating: str = Field(
        alias="Highest Contest Rating / Competitive Programming Level",
        min_length=1,
        max_length=150,
    )

    hackathons_participated: str = Field(
        alias="Number of Hackathons or Coding Competitions Participated In",
        min_length=1,
        max_length=50,
    )

    hackathon_wins: str = Field(
        alias="Hackathon / Technical Competition Wins or Finalist Finishes",
        min_length=1,
        max_length=50,
    )

    github_activity: str = Field(
        alias="GitHub Activity & Version Control Usage",
        min_length=1,
        max_length=255,
    )

    completed_projects: str = Field(
        alias="Number of Completed Technical Projects on Resume",
        min_length=1,
        max_length=50,
    )

    project_complexity: str = Field(
        alias="Highest Complexity Level of Your Best Project",
        min_length=1,
        max_length=500,
    )

    certifications: str = Field(
        alias="Number of Relevant Technical Certifications Completed",
        min_length=1,
        max_length=50,
    )

    prior_internship: str = Field(
        alias="Prior Mini-Internship / Industrial Training / Research Internship",
        min_length=1,
        max_length=150,
    )

    mock_interviews: str = Field(
        alias="Number of Mock Interviews Taken",
        min_length=1,
        max_length=50,
    )

    position_of_responsibility: str = Field(
        alias="Position of Responsibility",
        min_length=1,
        max_length=150,
    )

    @field_validator(
        "department",
        "primary_target_roles",
        "active_backlogs",
        "contest_rating",
        "hackathons_participated",
        "hackathon_wins",
        "github_activity",
        "completed_projects",
        "project_complexity",
        "certifications",
        "prior_internship",
        "mock_interviews",
        "position_of_responsibility",
        mode="before",
    )
    @classmethod
    def validate_categorical_fields(cls, value):
        if not isinstance(value, str):
            raise ValueError("Categorical values must be strings.")

        value = value.strip()

        if not value:
            raise ValueError("Categorical values cannot be blank.")

        return value

    @model_validator(mode="after")
    def validate_diploma_consistency(self):
        if self.has_diploma == 0 and self.diploma_percentage != 0:
            raise ValueError(
                "Diploma Percentage must be 0 when Has Diploma is 0."
            )

        if self.has_diploma == 1 and self.diploma_percentage <= 0:
            raise ValueError(
                "Diploma Percentage must be greater than 0 "
                "when Has Diploma is 1."
            )

        return self

class PredictionRequest(BaseModel):
    """Request body accepted by the prediction endpoint."""

    model_config = ConfigDict(extra="forbid")

    student: StudentProfile
    include_explanation: bool = True

class FeatureContribution(BaseModel):
    feature: str
    contribution: float

class PredictionExplanation(BaseModel):
    method: str
    output_space: str
    base_value_log_odds: float
    model_decision_score_log_odds: float
    reconstruction_error: float

    top_positive_contributions: list[FeatureContribution]
    top_negative_contributions: list[FeatureContribution]
    all_feature_contributions: list[FeatureContribution]

    interpretation_note: str

class PredictionResponse(BaseModel):
    """Structured response returned by the prediction endpoint."""

    student_id: int
    prediction_id: int

    predicted_class: Literal[0, 1]
    predicted_label: str = Field(
        min_length=1,
        max_length=100,
    )

    internship_success_probability: float = Field(
        ge=0.0,
        le=1.0,
    )

    internship_failure_probability: float = Field(
        ge=0.0,
        le=1.0,
    )

    classification_threshold: float = Field(
        ge=0.0,
        le=1.0,
    )

    model_name: str = Field(
        min_length=1,
        max_length=150,
    )

    explanation: PredictionExplanation | None = None

    @model_validator(mode="after")
    def validate_prediction_consistency(self):
        if abs(
            self.internship_success_probability
            + self.internship_failure_probability
            - 1.0
        ) > 0.000001:
            raise ValueError(
                "Success and failure probabilities must sum to 1."
            )

        expected_class = int(
            self.internship_success_probability
            >= self.classification_threshold
        )

        if self.predicted_class != expected_class:
            raise ValueError(
                "Predicted class is inconsistent with the threshold."
            )

        return self

class ModelStatusResponse(BaseModel):
    status: str
    model_loaded: bool
    shap_initialized: bool
    model_name: str
    feature_count: int
    threshold: float

class StudentProfileResponse(BaseModel):
    """Student profile retrieved from PostgreSQL."""

    id: int

    graduation_year: int
    department: str
    primary_target_roles: str

    cgpa: float
    tenth_percentage: float
    twelfth_percentage: float
    diploma_percentage: float
    has_diploma: int

    active_backlogs: str
    core_cs_fundamentals_knowledge: int
    highest_contest_rating: str
    number_of_hackathons: str
    hackathon_wins: str
    github_activity: str

    completed_projects: str
    project_complexity: str
    certifications: str
    prior_internship: str
    mock_interviews: str

    english_communication: int
    aptitude_preparedness: int
    position_of_responsibility: str

    created_at: datetime

class PredictionRecordResponse(BaseModel):
    """A saved prediction retrieved from PostgreSQL."""

    prediction_id: int
    student_id: int

    predicted_class: Literal[0, 1]

    predicted_label: str = Field(
        min_length=1,
        max_length=100,
    )

    internship_success_probability: float = Field(
        ge=0.0,
        le=1.0,
    )

    internship_failure_probability: float = Field(
        ge=0.0,
        le=1.0,
    )

    classification_threshold: float = Field(
        ge=0.0,
        le=1.0,
    )

    model_name: str = Field(
        min_length=1,
        max_length=150,
    )

    model_version: str | None = Field(
        default=None,
        max_length=100,
    )

    explanation: PredictionExplanation | None
    submitted_profile: dict[str, object] | None = None
    created_at: datetime

    @model_validator(mode="after")
    def validate_prediction_consistency(self):
        if abs(
            self.internship_success_probability
            + self.internship_failure_probability
            - 1.0
        ) > 0.000001:
            raise ValueError(
                "Success and failure probabilities must sum to 1."
            )

        expected_class = int(
            self.internship_success_probability
            >= self.classification_threshold
        )

        if self.predicted_class != expected_class:
            raise ValueError(
                "Predicted class is inconsistent with the threshold."
            )

        return self

class PredictionHistoryResponse(BaseModel):
    """Paginated prediction history belonging to a student."""

    # student_id: int
    student_id: int | None = None
    predictions: list[PredictionRecordResponse]

    # Pagination metadata
    skip: int
    limit: int
    total_predictions: int

class GuestPredictionResponse(BaseModel):
    """Prediction response for unauthenticated guest users."""

    predicted_class: Literal[0, 1]

    predicted_label: str = Field(
        min_length=1,
        max_length=100,
    )

    internship_success_probability: float = Field(
        ge=0.0,
        le=1.0,
    )

    internship_failure_probability: float = Field(
        ge=0.0,
        le=1.0,
    )

    classification_threshold: float = Field(
        ge=0.0,
        le=1.0,
    )

    model_name: str = Field(
        min_length=1,
        max_length=150,
    )

    explanation: PredictionExplanation | None = None

    @model_validator(mode="after")
    def validate_prediction_consistency(self):
        if abs(
            self.internship_success_probability
            + self.internship_failure_probability
            - 1.0
        ) > 0.000001:
            raise ValueError(
                "Success and failure probabilities must sum to 1."
            )

        expected_class = int(
            self.internship_success_probability
            >= self.classification_threshold
        )

        if self.predicted_class != expected_class:
            raise ValueError(
                "Predicted class is inconsistent with the threshold."
            )

        return self
