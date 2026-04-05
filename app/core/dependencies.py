"""
FastAPI dependencies for authentication and authorization.

All routers should import ``get_db``, ``get_current_user``, and
``require_role`` from this module so there is a single source of truth.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db as _get_db  # noqa: re-exported below
from app.core.security import decode_access_token
from app.models.user import User

http_bearer = HTTPBearer()


# ✅ FIXED
async def get_db():
    """Yield a SQLAlchemy session (re-exported from ``app.database``)."""
    db = next(_get_db())
    try:
        yield db
    finally:
        db.close()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(http_bearer),
    db: Session = Depends(get_db),
) -> User:
    """
    Decode the JWT bearer token and return the matching active user.

    Raises 401 if the token is invalid, the user doesn't exist,
    or the account is inactive.
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = int(payload["sub"])
    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive",
        )

    return user


def require_role(*allowed_roles: str):
    """
    Factory that returns a dependency ensuring the current user
    has one of the *allowed_roles*.

    Usage::

        @router.get("/admin-only")
        async def admin_endpoint(user: User = Depends(require_role("admin"))):
            ...
    """

    async def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {', '.join(allowed_roles)}",
            )
        return current_user

    return role_checker
