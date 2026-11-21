
from sqlalchemy.engine import Engine

from app.database.base import Base
from app.database.connection import engine

# Import models so SQLAlchemy registers their tables and relationships.
# from app.models import Prediction, Student  # noqa: F401
from app.models import Prediction, Student, User  # noqa: F401

def create_tables(database_engine: Engine = engine) -> None:
    """Create database tables that do not already exist."""
    Base.metadata.create_all(bind=database_engine)


if __name__ == "__main__":
    create_tables()
    print("Database tables created or already exist.")
