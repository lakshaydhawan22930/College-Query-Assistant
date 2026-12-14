# Login tokens (JWT) and the "who is calling, and are they allowed?" checks used by protected routes.
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import config
from app.db import get_db
from app.models import User
from app.schemas import UserOut

TOKEN_HOURS = 8
ALGORITHM = "HS256"

# Reads the "Authorization: Bearer <token>" header (auto_error=False so we can give our own message)
bearer_scheme = HTTPBearer(auto_error=False)


def create_token(user: User) -> str:
    """Makes a signed token that proves who the user is, valid for 8 hours."""
    if not config.JWT_SECRET:
        raise RuntimeError("JWT_SECRET is missing in backend/.env")
    expires_at = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    payload = {"sub": str(user.id), "role": user.role, "exp": expires_at}
    return jwt.encode(payload, config.JWT_SECRET, algorithm=ALGORITHM)


def to_user_out(user: User) -> UserOut:
    professor_id = user.professor.id if user.professor else None
    return UserOut(id=user.id, username=user.username, full_name=user.full_name,
                   role=user.role, professor_id=professor_id)


def not_logged_in() -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please log in first",
                         headers={"WWW-Authenticate": "Bearer"})


def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
                     db: Session = Depends(get_db)) -> User:
    """Turns the token in the request into the logged-in User, or answers 401."""
    if credentials is None:
        raise not_logged_in()
    try:
        payload = jwt.decode(credentials.credentials, config.JWT_SECRET, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise not_logged_in()  # expired, tampered with, or not a token at all

    user = db.get(User, user_id)
    if user is None:
        raise not_logged_in()
    return user


def require_role(role: str):
    """Use as Depends(require_role("professor")): only that role gets in, everyone else gets 403."""
    def check_role(user: User = Depends(get_current_user)) -> User:
        if user.role != role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Only {role}s can do this")
        return user
    return check_role
