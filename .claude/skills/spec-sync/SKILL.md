---
name: spec-sync
description: Compares the WHOLE College Query Assistant against docs/spec.md — every feature F1–F15, rule R1–R9, API endpoint, data-model column and screen — and writes output-reports/SPEC_SYNC.md listing what matches, what is missing and what drifted. Use when the user asks whether the app matches the spec, for a final check before a demo, or in Phase 8.
allowed-tools: PowerShell, Read, Grep, Glob, Write
---

# Spec Sync

`review-changes` looks only at what just changed. This skill checks **everything** against `docs/spec.md`, so nothing promised in the spec is forgotten and nothing in the code is undocumented.

## Rules
- **Never open `backend/.env`.** Never call the live `/api/chat` (it spends the user's Gemini quota).
- Read-only, except for the report. Fix gaps only after reporting them; ask before changing behaviour.

## Step 1: List what the code really has
1. **API routes**, from `backend/`:
   ```powershell
   .\venv\Scripts\python.exe -W ignore -c "from app.main import app; [print(sorted(item), path) for path, item in app.openapi()['paths'].items()]"
   ```
   (Use the OpenAPI list: newer FastAPI versions wrap included routers, so `app.routes` hides them.)
2. **Tables and columns:** `backend/app/models.py`.
3. **Screens:** `frontend/src/App.jsx` (routes) and `frontend/src/components/TopBar.jsx` (links per role).

## Step 2: Compare with the spec
| Spec part | Compare with | Look for |
|---|---|---|
| Section 3, F1–F15 | routers + pages | Each feature has a backend route **and** a screen that uses it |
| Section 4, R1–R9 | routers, `privacy.py`, `auth.py` | Each rule is enforced **in the backend** and has a test (`grep -rn "R7" backend/tests`) |
| Section 5, data model | `models.py` | Every column exists with the right type/limit; no extra columns that hold personal data |
| Section 6, chatbot | `matching.py`, `gemini.py`, `routers/chatbot.py` | Each numbered step is implemented |
| Section 7, API table | route list from Step 1 | Same methods, paths and roles (S)/(P); no undocumented routes |
| Section 8, screens | `App.jsx`, `TopBar.jsx`, pages | Every screen exists for the right role, with the listed contents |
| Section 9, config | `config.py`, `.env.example` | Same keys, sensible defaults |

## Step 3: Report
Write `output-reports/SPEC_SYNC.md` (replace the file each run) with:
- One table per spec section: `item | status (✅ matches / ⚠️ drifted / ❌ missing) | where (file:line) | note`
- A short "To fix" list, most important first.

In chat: the counts (✅/⚠️/❌) and the "To fix" list. Fix clear-cut gaps (a missing README line, a stale spec sentence) straight away; ask the user before changing how a feature behaves.
