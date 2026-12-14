# Hook (before Bash/PowerShell): blocks destructive commands and commands that print the .env file.
import re

from hook_utils import block, read_event

DANGEROUS_PATTERNS = [
    (r"\bdrop\s+(database|table|schema)\b", "drops a database/table"),
    (r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r", "force-deletes files (rm -rf)"),
    (r"\bremove-item\b.*-recurse", "deletes a folder (Remove-Item -Recurse)"),
    (r"\b(rmdir|rd)\b.*\s/s\b", "deletes a folder (rmdir /s)"),
    (r"\bgit\s+push\b.*(--force|\s-f\b)", "force-pushes git history"),
    (r"\bgit\s+reset\s+--hard\b", "throws away uncommitted work (git reset --hard)"),
    (r"\b(cat|type|more|less|get-content|gc|head|tail)\b[^|;]*\.env\b(?!\.example)", "prints the secret .env file"),
]

event = read_event()
command = event.get("tool_input", {}).get("command", "")

for pattern, meaning in DANGEROUS_PATTERNS:
    if re.search(pattern, command, flags=re.IGNORECASE):
        block(
            f"Blocked by block-dangerous hook: this command {meaning}. "
            "Ask the user first (project rule: ask before deleting), or let them run it themselves."
        )
