# College Query Assistant

A demo web app: students book help sessions with professors, professors approve or reject them, students review completed sessions, and a chatbot (Gemini) suggests matching professors.
The owner is new to Gen AI and web development, so explanations should be simple and step by step.

## Read first
- `docs/intent.md`: why the app exists
- `docs/spec.md`: what it must do (features F1–F15, rules R1–R9). **Follow it exactly. Update it before changing a feature.**
- `docs/plan.md`: the build phases and the current phase

## Stack
- `backend/`: FastAPI + SQLAlchemy + PostgreSQL, bcrypt + JWT login, `google-genai` for Gemini, `python-dotenv`
- `frontend/`: React + Vite, plain CSS

## Commands (Windows PowerShell; quote paths, because the folder name has spaces)
- Backend setup: `cd backend; python -m venv venv; .\venv\Scripts\Activate.ps1; pip install -r requirements.txt`
- Run the backend: `cd backend; .\venv\Scripts\Activate.ps1; fastapi dev` → http://localhost:8000
- Run the frontend: `cd frontend; npm install; npm run dev` → http://localhost:5173
- Tests: `cd backend; .\venv\Scripts\Activate.ps1; pytest -q`

## Rules
- **Never read, print or edit `backend/.env`.** The user puts their own secrets there. Only `.env.example` files may be edited. (The `protect-env` hook enforces this.)
- Never hard-code keys, passwords or secrets in code.
- Don't store or log emails or phone numbers (spec rule R9).
- Every new Python and JS file starts with a one-line comment saying what it's for.
- Every folder gets a short `README.md` saying what its files do.
- Keep code beginner-friendly: small functions, clear names, comments only where a step isn't obvious.
- Put all reports in `output-reports/`.
- Ask before deleting any file or folder.
- Every blocking rule (a hook, or a check that refuses user input) gets a row in `.claude/README.md` → "Everything that gets blocked", saying where it's enforced. Only create another file for it if really necessary.
- At the end of each task, run the `review-changes` skill, and tick the boxes in `docs/plan.md`.
