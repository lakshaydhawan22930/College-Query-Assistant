# backend/: the server (FastAPI + PostgreSQL + Gemini)

The backend receives requests from the website, checks who is asking and whether the request is allowed, reads and writes the database, and answers in JSON.

| File or folder | What it does |
|---|---|
| `app/` | The application code (see the table below) |
| `tests/` | Automatic tests (pytest). Run them with `.\venv\Scripts\python.exe -m pytest -q` |
| `requirements.txt` | The Python packages this server needs |
| `.env.example` | A template for your secrets. Copy it to `.env` and fill it in |
| `.env` | **Your real secrets** (DB password, Gemini key). Never shared, never committed |
| `pytest.ini` | Tells pytest where the tests are |
| `venv/` | The private package folder, created by `python -m venv venv`. Don't edit it |

## `app/`
| File | What it does | Phase |
|---|---|---|
| `__init__.py` | Marks `app` as a Python package | 1 |
| `main.py` | Creates the FastAPI app, allows the frontend to call it (CORS), and has `/health` | 1 |
| `config.py` | Reads the settings from `.env` (including `DB_SCHEMA`, default `cqa_project`) | 1 |
| `db.py` | Connects to PostgreSQL, creates the `cqa_project` schema and tables, gives each request a session, and runs one-time table upgrades at startup (admin role, reports, 30-minute appointment sessions, the student's "cleared" flag) | 2 |
| `models.py` | The 7 tables (incl. `reports` and `activity_log`) as Python classes, plus the database-level safety rules (ratings 1–5, valid statuses, no double-booking) | 2 |
| `passwords.py` | Hashes and checks passwords with bcrypt | 2 |
| `schemas.py` | Shapes of request and response data (checked automatically: lengths, allowed characters) | 3 |
| `auth.py` | Login tokens (JWT, valid for 8 hours), `get_current_user`, `require_role("professor")` | 3 |
| `routers/` | The API endpoints, one file per area (see `routers/README.md`) | 3–7 |
| `matching.py` | Chatbot matching (spec section 6, no AI): understands the message with rules, picks up to 5 professors, lists what exists (`catalogue`), and checks Gemini's understanding against it (`request_from_choices`) | 7 |
| `admin_account.py` | At startup, creates or updates the one admin account from `ADMIN_USERNAME` / `ADMIN_PASSWORD` in `.env` (never takes over a student's or professor's username) | 9 |
| `activity.py` | The admin's log history (F22): records each appointment step and report; fills in older appointments once at startup | 9 |
| `reports.py` | `check_text`: refuses saved text with contact details (or a payment request in a professor's note), saves a report for the admin with the details hidden, and logs it | 9 |
| `moderation.py` | Spots professor notes that ask students for money (rule R11); the note is refused and reported | 9 |
| `privacy.py` | Spots contact details (6+ digits, full/partial emails, email-provider words; real dates are fine) and hides them (rule R9) | 7 |
| `gemini.py` | Talks to Gemini: **understands** questions the rules can't (JSON answer, step 4b), and **writes** short answers from facts our code chose (professors, or the list of subjects/departments/languages). Returns nothing on any error so the chatbot falls back | 7 |

Interactive API docs (try every endpoint in the browser): http://localhost:8000/docs (while the server is running).
