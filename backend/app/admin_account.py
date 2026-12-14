# Creates or updates the one admin account from ADMIN_USERNAME / ADMIN_PASSWORD in .env (spec section 2).
import logging
import re

from sqlalchemy.orm import Session

from app import config
from app.models import User
from app.passwords import hash_password, verify_password

logger = logging.getLogger("uvicorn.error")  # shows up in the server's terminal


def settings_problem(username: str, password: str) -> str | None:
    """Why the .env admin settings can't be used, or None if they're fine. Never includes the password."""
    if not username or not password:
        return "ADMIN_USERNAME or ADMIN_PASSWORD is empty in backend/.env, so there is no admin login"
    if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
        return "ADMIN_USERNAME must be 3-30 letters, digits or _"
    if not 8 <= len(password) <= 72:
        return "ADMIN_PASSWORD must be 8-72 characters"
    return None


def ensure_admin_account(db: Session) -> None:
    """Runs at startup: make the admin account match .env, and keep exactly one admin."""
    username, password = config.ADMIN_USERNAME.strip(), config.ADMIN_PASSWORD
    problem = settings_problem(username, password)
    if problem:
        logger.warning(problem)
        return

    existing = db.query(User).filter_by(username=username).first()
    if existing and existing.role != "admin":
        logger.warning("ADMIN_USERNAME '%s' already belongs to a %s. Choose another admin username.",
                       username, existing.role)
        return

    # Exactly one admin: if ADMIN_USERNAME was changed, the old admin login stops working
    db.query(User).filter(User.role == "admin", User.username != username).delete()

    if existing is None:
        db.add(User(username=username, full_name="Admin", role="admin", password_hash=hash_password(password)))
        logger.info("Admin account '%s' created from backend/.env", username)
    elif not verify_password(password, existing.password_hash):
        existing.password_hash = hash_password(password)
        logger.info("Admin password updated from backend/.env")
    db.commit()
