# College Query Assistant

A demo web app where students book help sessions with professors, professors approve or reject them, and students review completed sessions. It also has a chatbot that suggests the right professor (powered by Google Gemini, free tier).

## What's in this folder
| Folder or file | What it is |
|---|---|
| `docs/` | The plan before the code: `intent.md` (why), `spec.md` (what), `plan.md` (in what order). **Start here.** |
| `backend/` | The server (Python, FastAPI). It talks to the PostgreSQL database and to Gemini. |
| `frontend/` | The website students and professors use (React + Vite). |
| `.claude/` | Claude Code setup for this project: **hooks** (automatic safety checks) and **skills** (reusable jobs) |
| `output-reports/` | Reports written by the skills (test logs, reviews, …) |
| `CLAUDE.md` | Rules Claude Code follows when working on this project |
| `.mcp.json` | Connects Claude Code to the database through the **Postgres MCP server** (`postgres-mcp`; used only for read queries during development, but read-only isn't enforced: this version has no restricted mode). The password isn't in this file: it comes from the Windows variable `CQA_DATABASE_URI` |
| `.gitignore` | Files git must never save (for example `.env` with your secrets) |

## How the pieces talk to each other
```
Browser (React, port 5173)  ──HTTP/JSON──►  FastAPI backend (port 8000)  ──►  PostgreSQL (port 5432)
                                                     │
                                                     └──►  Gemini API (chatbot only)
```

## First-time setup (Windows PowerShell)
You need: **Python 3.10+**, **Node.js LTS** (https://nodejs.org), **PostgreSQL**, and a free **Gemini API key** (https://aistudio.google.com/apikey).

1. **Create the database** (it asks for your postgres password):
   ```powershell
   & "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -c "CREATE DATABASE college_query;"
   ```
2. **Backend secrets:** copy `backend\.env.example` to `backend\.env`, then open `.env` and fill in your postgres password, Gemini key (`GEMINI_MODEL=gemini-3.5-flash-lite`) a random `JWT_SECRET`, and the admin's `ADMIN_USERNAME` / `ADMIN_PASSWORD` (the admin account is created when the backend starts). To make a strong secret, run this and paste the output:
   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
   (If the secret is weak, the backend prints a warning when it starts.)
3. **Backend packages:**
   ```powershell
   cd backend
   python -m venv venv
   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
4. **Frontend packages:**
   ```powershell
   cd frontend
   copy .env.example .env
   npm install
   ```

## Run it
In two terminals:
```powershell
cd backend;  .\venv\Scripts\Activate.ps1; fastapi dev    # http://localhost:8000/docs
cd frontend; npm run dev                                 # http://localhost:5173
```
`fastapi dev` is FastAPI's own development command (the backend's `npm run dev`): it finds `app/main.py` by itself, runs it with the Uvicorn web server, and restarts it whenever you save a file.
Or, in Claude Code, ask it to **start the app** (the `start-app` skill does both and checks them).

## Run the tests
```powershell
cd backend; .\venv\Scripts\python.exe -m pytest -q
```
The tests use the real database but undo every change afterwards, and they **never call the real Gemini** (it is faked), so they don't use your free quota.

## Demo accounts (⚠️ demo only)
| Role | Username | Password |
|---|---|---|
| Admin | `ADMIN_USERNAME` from `backend/.env`. Log in at http://localhost:5173/admin/login ("Admin? Log in here" under the normal login) | `ADMIN_PASSWORD` from `backend/.env` |
| Professor | `ghei_anu` (Dr. Anu Ghei, Data Science: Statistics, Prediction Models) | `anu123` |
| Professor | `suri_ashish`, `puri_shalini`, `sethi_vikram`, `bains_ranjit` | the ones you set when you added them |
| Student | `gupta_aman`, `mathur_riya` | the ones you set when you added them |

These passwords are for this local demo only. Students can also create their own account on the Sign up page.

## Demo script (under 5 minutes)
The full flow from `docs/intent.md`. Start the app first (see "Run it"), and use a **private/incognito window** for the professor so you can stay logged in as both.

| # | Who | Do this | What to point out |
|---|---|---|---|
| 1 | Student | **Sign up** with a new username | Only students can sign up; no email or phone asked (privacy rule R9) |
| 2 | Student | **Ask the assistant**: "I need help with statistics for my exam" | Our code picks the professor from the database; Gemini only writes the friendly reply |
| 3 | Student | Click **Book** on Dr. Anu Ghei → pick a slot and date, subject **Statistics**, a chapter → **Request appointment** | Subject/topic come from her subjects and the syllabus; the date must match the slot's day |
| 4 | Professor | Log in as `ghei_anu` → **Requests** → **Approve** with a note | Only she can approve her own requests |
| 5 | Professor | **Mark completed** | Status flow: pending → approved → completed |
| 6 | Student | **My appointments → Past → ★ Leave a review** (e.g. 5 stars) | Reviews only after a completed session, one per session |
| 7 | Student | Open Dr. Anu Ghei's profile | The new review and the updated average rating |
| 8 | Bonus | Chat: "My email is test@gmail.com, who is free on Friday?" | The email is removed before anything is processed (🔒 note) |

**If Gemini's free limit runs out during the demo,** the chatbot still shows the right professor cards with a plain reply. That's on purpose (spec F15): the app never depends on the AI to work.

## Reports
`output-reports/` holds what the checks found: `API_TEST_LOG.md` (live booking flow), `PII_CHECK.md` (privacy), `REVIEW_LOG.md` (code reviews), `SPEC_SYNC.md` (app vs spec), `SECURITY_REVIEW.md`, and `FOLDER_REPORT.md` (project summary).
