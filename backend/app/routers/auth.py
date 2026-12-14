# Routes for sign-up (F1), login (F2), admin login (F16) and "who am I" (/api/auth/...).
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import create_token, get_current_user, to_user_out
from app.db import get_db
from app.models import User
from app.passwords import hash_password, verify_password
from app.schemas import LoginIn, SignupIn, TokenOut, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

USERNAME_TAKEN = "That username is already taken"


@router.post("/signup", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def signup(body: SignupIn, db: Session = Depends(get_db)):
    """F1: a student creates an account and is logged in straight away."""
    if db.query(User).filter_by(username=body.username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=USERNAME_TAKEN)

    user = User(username=body.username, full_name=body.full_name,
                password_hash=hash_password(body.password), role="student")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two sign-ups with the same name at the same moment
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=USERNAME_TAKEN)

    db.refresh(user)
    return TokenOut(access_token=create_token(user), user=to_user_out(user))


def check_login(db: Session, body: LoginIn, admin_page: bool) -> TokenOut:
    """Same error for unknown username, wrong password and the wrong login page, so nothing is revealed."""
    user = db.query(User).filter_by(username=body.username.strip()).first()
    right_page = user is not None and (user.role == "admin") == admin_page
    if not right_page or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    return TokenOut(access_token=create_token(user), user=to_user_out(user))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    """F2: students and professors. The admin uses /admin-login instead (F16)."""
    return check_login(db, body, admin_page=False)


@router.post("/admin-login", response_model=TokenOut)
def admin_login(body: LoginIn, db: Session = Depends(get_db)):
    """F16: only the admin account can log in here."""
    return check_login(db, body, admin_page=True)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    """Who is logged in (the frontend uses this to check its saved token still works)."""
    return to_user_out(user)
