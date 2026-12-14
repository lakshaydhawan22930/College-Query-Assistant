# Hook (session start): reads the "Current phase" line from docs/plan.md and tells Claude and the user.
from hook_utils import PROJECT_ROOT, print_json, read_event

read_event()
plan_file = PROJECT_ROOT / "docs" / "plan.md"

phase_line = "Current phase: unknown (docs/plan.md not found)"
if plan_file.exists():
    for line in plan_file.read_text(encoding="utf-8").splitlines():
        if "Current phase:" in line:
            phase_line = line.replace("*", "").strip()
            break

print_json({
    "systemMessage": f"College Query Assistant | {phase_line}",
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": f"{phase_line}. Read docs/plan.md for the checklist before starting work.",
    },
})
