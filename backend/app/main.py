# Starting point of the backend: creates the FastAPI app and plugs in all routes.
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import config
from app.activity import fill_in_older_history
from app.admin_account import ensure_admin_account
from app.db import SessionLocal, create_tables
from app.routers import admin, appointments, auth, chatbot, professors, reviews

PLACEHOLDER_FROM_ENV_EXAMPLE = "change-me-to-a-long-random-string"  # public text from .env.example, not a secret

logger = logging.getLogger("uvicorn.error")  # shows up in the server's terminal


def warn_if_weak_jwt_secret():
    """Anyone who knows the secret can forge a login, so the example value or a short one is dangerous."""
    if config.JWT_SECRET in ("", PLACEHOLDER_FROM_ENV_EXAMPLE) or len(config.JWT_SECRET) < 32:
        logger.warning("JWT_SECRET in backend/.env is missing, the example value, or shorter than 32 characters. "
                       "Make it a long random string, e.g. the output of: python -c \"import secrets; "
                       "print(secrets.token_urlsafe(48))\"")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once when the server starts: tables exist, the login secret is strong, the admin account matches .env."""
    create_tables()
    warn_if_weak_jwt_secret()
    with SessionLocal() as db:
        ensure_admin_account(db)
        fill_in_older_history(db)  # F22: only does something the first time (while the log is empty)
    yield


app = FastAPI(title="College Query Assistant API", lifespan=lifespan)

# CORS lets the React app (a different port) call this API from the browser.
# Any local port is allowed, because Vite moves to 5174, 5175, ... when 5173 is busy.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.FRONTEND_ORIGIN],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def bad_input(request: Request, error: RequestValidationError):
    """Spec section 7: bad input is a 400 with one readable message (FastAPI's default is 422)."""
    first = error.errors()[0]
    message = first["msg"].removeprefix("Value error, ")
    field = first["loc"][-1] if first.get("loc") else "body"
    # Whole-form checks (like "end after start") have no single field, so show just the message
    detail = message if field == "body" else f"{field}: {message}"
    return JSONResponse(status_code=400, content={"detail": detail})


app.include_router(auth.router)
app.include_router(professors.router)
app.include_router(appointments.router)
app.include_router(reviews.router)
app.include_router(chatbot.router)
app.include_router(admin.router)


@app.get("/health")
def health():
    """Quick check that the server is running."""
    return {"status": "ok"}
