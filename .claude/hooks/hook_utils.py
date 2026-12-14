# Shared helpers for all hook scripts: read the event Claude Code sends, block with a message.
import json
import sys
from pathlib import Path

# The project root is two folders up from this file (.claude/hooks/ -> project)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def read_event():
    """Claude Code sends the event as JSON on standard input."""
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    return json.loads(raw) if raw.strip() else {}


def block(message):
    """Exit code 2 = stop this action and show the message to Claude."""
    sys.stderr.buffer.write((message + "\n").encode("utf-8"))
    sys.exit(2)


def print_json(data):
    """Print a JSON answer back to Claude Code (UTF-8 safe on Windows)."""
    sys.stdout.buffer.write(json.dumps(data).encode("utf-8"))
