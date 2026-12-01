
from sqlalchemy import text

from app.database.connection import engine


def test_postgresql_connection():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user")
        ).one()

    # assert result[0] == "internship_predictor"
    assert result[0] == "internship_predictor_test"
    assert result[1] == "internship_admin"
