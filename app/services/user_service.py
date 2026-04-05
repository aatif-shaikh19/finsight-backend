"""
User service layer — all user-related database operations.

Every public function accepts a SQLAlchemy ``Session`` as its first
argument so that the caller (a router) controls the session lifecycle.
"""

from app.core.exceptions import NotFoundException, DuplicateResourceException, BadRequestException
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate

# --------------------------------------------------------------------------- #
# Queries
# --------------------------------------------------------------------------- #

def get_user_by_email(db: Session, email: str) -> User | None:
    """Return a user by email, or ``None`` if not found."""
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db: Session, user_id: int) -> User:
    """Return a user by primary key, or raise NotFoundException."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundException(f"User with id {user_id} not found")
    return user

def get_all_users(
    db: Session, skip: int = 0, limit: int = 20
) -> tuple[list[User], int]:
    """
    Return a page of users and the total count.

    Returns:
        (users_list, total_count)
    """
    total = db.query(User).count()
    users = db.query(User).offset(skip).limit(limit).all()
    return users, total


# --------------------------------------------------------------------------- #
# Mutations
# --------------------------------------------------------------------------- #

def create_user(db: Session, data: UserCreate) -> User:
    """
    Register a new user with the default role ``viewer``.

    Raises 400 if the email is already taken.
    """
    if get_user_by_email(db, data.email):
        raise DuplicateResourceException("Email already registered")


    user = User(
        name=data.name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role="viewer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    """
    Validate credentials and return the user, or ``None`` on failure.
    """
    user = get_user_by_email(db, email)
    if user is None:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def update_user(db: Session, user_id: int, data: UserUpdate) -> User:
    """
    Partially update a user's profile (name / email).

    Raises 404 if the user doesn't exist, 409 if the new email is
    already taken by another user.
    """
    user = get_user_by_id(db, user_id)

    if data.name is not None:
        user.name = data.name

    if data.email is not None and data.email != user.email:
        if get_user_by_email(db, data.email):
            raise DuplicateResourceException("Email already registered")

        user.email = data.email

    db.commit()
    db.refresh(user)
    return user


def update_user_role(db: Session, user_id: int, role: str) -> User:
    """Change a user's role. Raises 404 if not found."""
    user = get_user_by_id(db, user_id)
    user.role = role
    db.commit()
    db.refresh(user)
    return user


def update_user_status(db: Session, user_id: int, is_active: bool) -> User:
    """Activate or deactivate a user. Raises 404 if not found."""
    user = get_user_by_id(db, user_id)
    user.is_active = is_active
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int) -> None:
    """Permanently delete a user. Raises 404 if not found."""
    user = get_user_by_id(db, user_id)
    db.delete(user)
    db.commit()
