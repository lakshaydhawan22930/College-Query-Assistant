# Hook (when Claude stops): if backend code changed since the last green run, run pytest; failing tests block stopping.
import subprocess
from pathlib import Path

from hook_utils import PROJECT_ROOT, print_json, read_event

BACKEND = PROJECT_ROOT / "backend"
VENV_PYTHON = BACKEND / "venv" / "Scripts" / "python.exe"
LAST_GREEN_MARKER = PROJECT_ROOT / ".claude" / "hooks" / ".last_green_run"


def newest_backend_change():
    times = [
        f.stat().st_mtime
        for f in BACKEND.rglob("*.py")
        if "venv" not in f.parts and "__pycache__" not in f.parts
    ]
    return max(times, default=0)


event = read_event()

# Claude is already fixing a failure from this hook; don't loop forever
if event.get("stop_hook_active"):
    raise SystemExit(0)

last_green = LAST_GREEN_MARKER.stat().st_mtime if LAST_GREEN_MARKER.exists() else 0
if not VENV_PYTHON.exists() or newest_backend_change() <= last_green:
    raise SystemExit(0)

result = subprocess.run(
    [str(VENV_PYTHON), "-m", "pytest", "-q", "--no-header"],
    cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", errors="replace",
)

if result.returncode == 0:
    LAST_GREEN_MARKER.touch()
    print_json({"systemMessage": "tests-on-stop: backend tests passed."})
else:
    tail = "\n".join((result.stdout + result.stderr).splitlines()[-30:])
    print_json({
        "decision": "block",
        "reason": f"tests-on-stop hook: backend tests are failing. Fix them before finishing.\n{tail}",
    })
