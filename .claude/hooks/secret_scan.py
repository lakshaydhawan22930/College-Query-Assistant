# Hook (before Edit/Write): blocks code that contains a real API key, DB password or hard-coded JWT secret.
import re

from hook_utils import block, read_event

# Passwords that are obviously placeholders are allowed (e.g. in .env.example or docs)
PLACEHOLDER_PASSWORDS = {"your_password", "password", "user", "pass", "postgres", "test", "xxx"}

GEMINI_KEY = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
DB_URL_WITH_PASSWORD = re.compile(r"postgres(?:ql)?(?:\+\w+)?://[^:\s/@]+:([^@\s]+)@")
HARDCODED_JWT_SECRET = re.compile(r"JWT_SECRET\s*=\s*[\"'][^\"']+[\"']")


def find_problem(file_path, text):
    if GEMINI_KEY.search(text):
        return "a Gemini API key (starts with 'AIza')"
    for match in DB_URL_WITH_PASSWORD.finditer(text):
        if match.group(1).lower() not in PLACEHOLDER_PASSWORDS:
            return "a database URL with a real password"
    if file_path.endswith(".py") and HARDCODED_JWT_SECRET.search(text):
        return "a hard-coded JWT_SECRET (read it from .env via app/config.py instead)"
    return None


event = read_event()
tool_input = event.get("tool_input", {})
file_path = tool_input.get("file_path", "")
new_text = tool_input.get("content") or tool_input.get("new_string") or ""

problem = find_problem(file_path, new_text)
if problem:
    block(
        f"Blocked by secret-scan hook: this change to '{file_path}' contains {problem}. "
        "Secrets belong only in backend/.env. Use a placeholder or read it from config."
    )
