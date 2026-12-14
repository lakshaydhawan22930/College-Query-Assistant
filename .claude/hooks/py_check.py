# Hook (after Edit/Write of a .py file): checks for syntax errors and the one-line purpose comment.
import py_compile
from pathlib import Path

from hook_utils import block, read_event

event = read_event()
file_path = event.get("tool_input", {}).get("file_path", "")
path = Path(file_path)

skip = (not file_path.endswith(".py")) or ("venv" in path.parts) or (not path.exists())
if not skip:
    try:
        py_compile.compile(str(path), doraise=True)
    except py_compile.PyCompileError as error:
        block(f"py-check hook: syntax error in {path.name}. Fix it now:\n{error.msg}")

    first_line = path.read_text(encoding="utf-8").lstrip().splitlines()[:1]
    if not first_line or not first_line[0].startswith("#"):
        block(f"py-check hook: {path.name} is missing the one-line purpose comment at the top (project rule).")
