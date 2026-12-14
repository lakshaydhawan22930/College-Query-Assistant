# Hook (before Read/Edit/Write): blocks Claude from touching real .env files that hold secrets.
from pathlib import Path

from hook_utils import block, read_event


def is_secret_env_file(file_path):
    name = Path(file_path).name.lower()
    if name == ".env.example":
        return False
    return name == ".env" or name.startswith(".env.")


event = read_event()
file_path = event.get("tool_input", {}).get("file_path", "")

if file_path and is_secret_env_file(file_path):
    block(
        f"Blocked by protect-env hook: '{Path(file_path).name}' holds the user's secrets. "
        "Claude must not read or edit it. Edit .env.example instead, or ask the user to change .env themselves."
    )
