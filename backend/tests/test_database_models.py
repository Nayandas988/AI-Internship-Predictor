
from sqlalchemy import inspect

from app.database.base import Base
from app.models import Student, Prediction


def test_both_models_are_registered():
    assert "students" in Base.metadata.tables
    assert "predictions" in Base.metadata.tables


def test_student_has_18_active_and_4_legacy_profile_columns():
    columns = inspect(Student).columns

    excluded = {"id", "user_id", "created_at"}

    profile_columns = {
        column.key
        for column in columns
        if column.key not in excluded
    }

    legacy_columns = {
        "graduation_year",
        "department",
        "diploma_percentage",
        "has_diploma",
    }

    assert len(profile_columns) == 22
    assert legacy_columns.issubset(profile_columns)
    assert len(profile_columns - legacy_columns) == 18
    

# def test_student_has_all_22_predictors():
#     columns = inspect(Student).columns

#     # excluded = {"id", "created_at"}
#     excluded = {"id", "user_id", "created_at"}
#     predictor_columns = {
#         column.key
#         for column in columns
#         if column.key not in excluded
#     }

#     assert len(predictor_columns) == 22


def test_prediction_has_student_foreign_key():
    foreign_keys = {
        foreign_key.target_fullname
        for foreign_key in Prediction.__table__.foreign_keys
    }

    assert "students.id" in foreign_keys


def test_student_prediction_relationship():
    assert Student.predictions.property.back_populates == "student"
    assert Prediction.student.property.back_populates == "predictions"


def test_prediction_explanation_uses_jsonb():
    explanation_column = Prediction.__table__.columns["explanation"]

    assert explanation_column.type.__class__.__name__ == "JSONB"
