---
name: review-changes
description: Reviews only the files changed in the current task against docs/spec.md and the project rules before the task is called finished, then lists problems with file:line. Use at the end of every task or phase, or when the user asks to review changes, check my changes, or "is this done".
---

# Review Changes

A focused review of **what just changed**, not of the whole app (that's `spec-sync`). Work from the project root.

## Step 1: Find the changed files
- **If this is a git repo:** `git status --porcelain` (changed + new files).
- **Otherwise:** list files modified after the marker file `.claude/skills/review-changes/.last_review`, or in the last 24 hours if there is no marker:
  ```powershell
  $since = if (Test-Path .claude\skills\review-changes\.last_review) { (Get-Item .claude\skills\review-changes\.last_review).LastWriteTime } else { (Get-Date).AddDays(-1) }
  Get-ChildItem -Recurse -File | Where-Object { $_.LastWriteTime -gt $since -and $_.FullName -notmatch '\\(venv|node_modules|__pycache__|dist|\.pytest_cache)\\' -and $_.Name -ne '.env' }
  ```
- Never open `backend/.env` or `frontend/.env`.

## Step 2: Read each changed file and check it
| # | Check | Where it comes from |
|---|---|---|
| 1 | Does it do what the spec says? Compare against the matching F-number, API row, screen and data-model columns | `docs/spec.md` |
| 2 | Are the business rules enforced in the **backend** (not only hidden in the UI)? R1–R9 | spec section 4 |
| 3 | Are the error codes right (400/401/403/404/409)? | spec section 7 |
| 4 | No secrets in code, no email or phone fields, nothing sensitive printed or logged | CLAUDE.md, R8, R9 |
| 5 | A one-line purpose comment at the top of every new code file | CLAUDE.md |
| 6 | Each folder with new files has its `README.md` updated | CLAUDE.md |
| 7 | Tests exist for the new behaviour and `pytest -q` passes | plan routine |
| 8 | Beginner-friendly: clear names, no dead code, no leftover `print` debugging | CLAUDE.md |
| 9 | `docs/plan.md` boxes are ticked for the finished work | plan |

Also look for real bugs: wrong variable, missing `await`, unhandled `None`, an off-by-one in dates or times, and a missing role check.

## Step 3: Report
1. In chat, give a short table: `file:line | problem | fix`, most serious first. If nothing is wrong, say "No problems found" and list what was checked.
2. Append the same table, with the date and phase, to `output-reports/REVIEW_LOG.md`.
3. **Fix** clear-cut problems (a missing comment, a missing README line, an unticked box) right away. For anything that changes behaviour, ask the user first.
4. Refresh the marker so the next review only sees newer changes:
   `New-Item -ItemType File -Force .claude\skills\review-changes\.last_review | Out-Null`
