# Password hashing with bcrypt (rule R8): we store only the hash, never the real password.
import bcrypt


def hash_password(plain_password: str) -> str:
    """Turns a password into a salted bcrypt hash (different every time, even for the same password)."""
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """True if the password matches the stored hash."""
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
