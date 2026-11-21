
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models import User


class EmailAlreadyRegisteredError(Exception):
    """Raised when an email address is already registered."""


# Used to perform password verification when an email does not exist.
# This reduces timing differences between existing and unknown accounts.
_DUMMY_PASSWORD_HASH = hash_password(
    "dummy-password-used-only-for-timing-protection"
)


def normalize_email(email: str) -> str:
    """Normalize email addresses before storing or searching."""
    return email.strip().lower()


def register_user(
    db: Session,
    email: str,
    password: str,
) -> User:
    """Create a user account with a securely hashed password."""

    normalized_email = normalize_email(email)

    existing_user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if existing_user is not None:
        raise EmailAlreadyRegisteredError

    user = User(
        email=normalized_email,
        hashed_password=hash_password(password),
        is_active=True,
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError as exc:
        db.rollback()

        # Only classify the named email uniqueness constraint
        # as a duplicate registration.
        original_error = getattr(exc, "orig", None)
        diagnostics = getattr(original_error, "diag", None)
        constraint_name = getattr(
            diagnostics,
            "constraint_name",
            None,
        )

        if constraint_name == "uq_users_email":
            raise EmailAlreadyRegisteredError from None

        # Do not hide unrelated database integrity errors.
        raise

    except Exception:
        db.rollback()
        raise

    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    """Verify user credentials and reject inactive accounts."""

    normalized_email = normalize_email(email)

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if user is None:
        verify_password(password, _DUMMY_PASSWORD_HASH)
        return None

    if not verify_password(password, user.hashed_password):
        return None

    if not user.is_active:
        return None

    return user
