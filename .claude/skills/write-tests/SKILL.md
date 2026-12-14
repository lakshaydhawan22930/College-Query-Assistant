---
name: write-tests
description: Writes pytest unit and integration tests for new or changed backend code in the College Query Assistant, following the project's test setup (rolled-back DB session, API client fixture), then runs them. Use when the user asks to write, add or improve tests, or at the end of a phase.
---

# Write Tests

Tests live in `backend/tests/`, one file per area (`test_<area>.py`). Run them from `backend/` with `.\venv\Scripts\python.exe -m pytest -q`.

## Step 1: Decide what to test
For each new or changed feature, read its F-number and its rules (R1–R9) in `docs/spec.md`. Write:
- **One success case** per endpoint.
- **One refusal case per rule**, checking the exact status code: 400 bad input, 401 no token, 403 wrong role or not yours, 404 missing, 409 conflict.
- **A wrong-role case** for every protected endpoint.
- **Unit tests** for pure helpers (matching, date checks, …), with no database.

## Step 2: Use the existing fixtures (don't reinvent them)
| Fixture | Where | What it gives |
|---|---|---|
| `db` | `tests/conftest.py` | A real PostgreSQL session that is **rolled back** after each test, so it never leaves data behind |
| `client` | `tests/test_auth.py` (move it to `conftest.py` when a second file needs it) | A `TestClient` whose `get_db` is the rolled-back `db` |

Create the people a test needs inside the test, with `hash_password(...)` and `db.flush()`. Never rely on the user's real rows (their ids and names change).

To log in inside a test, POST to `/api/auth/login` and send `{"Authorization": f"Bearer {token}"}`.

## Step 3: Style
- Start each file with a one-line purpose comment.
- Name each test as a sentence: `test_student_cannot_approve_an_appointment`.
- Mention the rule in the name or a comment (`# R5`).
- Never put real passwords or keys in tests. Use made-up values like `"testpass123"`.

## Step 4: Run and report
Run the whole suite. If anything fails, fix the **code** when the test matches the spec; fix the **test** only if the test is wrong. Report "N passed", and update `backend/tests/README.md` with one line per new file.
