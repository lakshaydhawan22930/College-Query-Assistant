# Reads settings from backend/.env so secrets never live in the code.
import os
from pathlib import Path

from dotenv import load_dotenv

# .env sits in the backend folder, one level above this file
BACKEND_FOLDER = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_FOLDER / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "")
# All of this app's tables live in their own PostgreSQL schema (not "public")
DB_SCHEMA = os.getenv("DB_SCHEMA", "cqa_project")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
JWT_SECRET = os.getenv("JWT_SECRET", "")
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
# The one admin account (spec section 2): created or updated when the backend starts
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
