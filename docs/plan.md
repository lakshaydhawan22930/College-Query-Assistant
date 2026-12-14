# Plan: College Query Assistant

> **What this file is:** the **build order**: phases 0 → 8, each with a checklist and a "Check" step where you test it.
> Boxes get ticked `[x]` as work is done, so at any time you can see what's finished and what's next.

**Current phase: All phases done (Phases 0 to 9 complete, tested by you on 2026-11-10)**

> The `phase-banner` hook reads the line above at the start of each session. Update it whenever a phase is finished.

Each phase ends with this routine: `write-tests` → `pytest` → `pii-check` → `review-changes` → **you test it with `start-app`** → you approve → next phase.
(`write-tests` and `pii-check` exist from Phase 3 on.)

**Explaining as we go:** every new folder gets a short `README.md` saying what it contains and what each file does, and every new file has a one-line note at the top saying what it's for.

## ✅ Progress log
| Phase | Status | Date | Notes |
|---|---|---|---|
| 0: Docs | ✅ Done | 2026-10-27 | intent, spec and plan approved |
| 1: Setup | ✅ Done | 2026-10-27 | Backend `/health` + React page verified live; 6 hooks, 6 skills |
| 2: Database | ✅ Done | 2026-10-27 | 5 tables in schema `cqa_project`; data added by you through SQL (5 professors, 10 slots, 2 students); 19 tests pass |
| 3: Login | ✅ Done | 2026-10-27 | Sign up, login, role-based pages; verified live with `ghei_anu` / `anu123`; 32 tests pass; PII check clean |
| UI redesign | ✅ Done | 2026-10-27 | Inter font, photo banners (`frontend/public/campus.jpg`), split login, landing page; checked in a headless browser |
| 4: Professors | ✅ Done | 2026-10-27 | Browse + filters, profile page, professor edits profile, availability toggle and slots; 48 tests pass |
| 5: Appointments | ✅ Done | 2026-10-27 | Book, cancel, approve or reject with a note, complete; rules R1–R6; editable professor name synced to users; 68 tests + 15/15 live API checks |
| 6: Reviews | ✅ Done | 2026-10-28 | Create + list reviews, review form, reviews on Professor detail and My profile; R7 enforced; 87 tests + 20/20 live API checks. Extras you asked for: 30-min time wheel, centred success pop-up, syllabus Subject/Topic dropdowns (help-type toggle removed), `fastapi dev` start command |
| 7: Chatbot | ✅ Done | 2026-11-04 | `/api/chat` with rule matching + Gemini (`gemini-3.5-flash-lite`), PII removed first, greetings/money/off-topic handled, fallback reply, AI understanding of synonyms and "list of subjects"; 250 tests pass; real AI replies tested by you |
| 8: Polish | ✅ Done | 2026-11-10 | Styling, spec-sync, security review, folder report, README demo script; 5-minute demo tested by you; 250 tests pass |
| 9: Admin | ✅ Done | 2026-11-10 | Admin login, manage professors and slots, reports, log history (extra phase, added later); admin flow tested by you; 250 tests pass |

---

## Phase 0: Docs
- [x] `docs/intent.md`: why, who, goals, out of scope
- [x] `docs/spec.md`: features, rules, data model, API, screens
- [x] `docs/plan.md`: this file
- [x] **You review and approve the docs** (approved 2026-10-27)

## Phase 1: Setup, hooks and first skills
- [x] `CLAUDE.md`, `README.md` and `.gitignore` in the main folder
- [x] Hooks in `.claude/settings.json` + `.claude/hooks/`: `protect-env`, `secret-scan`, `block-dangerous`, `py-check`, `tests-on-stop`, `phase-banner`
- [x] Copy the `folder-report` skill into `.claude/skills/`
- [x] Skills: `start-app`, `add-feature`, `review-changes`
- [x] Create the PostgreSQL database `college_query` (done by you)
- [x] Backend skeleton: `app/main.py` with `/health`, CORS, `requirements.txt`, `.env.example`
- [x] Frontend skeleton: Vite + React, top bar, empty pages, `api.js`
- [x] `npm install` + check the page loads (Node v24.22.1)
- **Check:** `/health` returns `{"status": "ok"}` ✅ and the React page loads ✅ (both verified live)
- 👉 **From here on, open VS Code in the `College Query Assistant` folder**

## Phase 2: Database
- [x] `db.py` (engine + session) and `models.py` (5 tables), all in their own schema **`cqa_project`** (not `public`)
- [x] Create the schema + tables on startup
- [x] Demo data loaded by you through SQL: 5 professors (10 slots) + 2 students
- [x] Tests: 19 passing (they roll back, so no data is left behind)
- **Check:** the tables and data are visible through the Postgres MCP server

## Phase 3: Login
- [x] `auth.py`: bcrypt hashing, JWT create and verify, `current_user`, role checks
- [x] Routes: signup, login, me
- [x] Pages: Login, Sign up; token kept in the browser; links shown depend on the role
- [x] Skills: `write-tests`, `pii-check` (+ `phase-done`)
- [x] Tests: hashing, bad login, signup validation, role blocked (403)
- **Check:** log in as a student and as a professor ✅ (API verified live)

## Phase 4: Professors
- [x] Routes: list with filters, detail, edit own profile, add and remove slots
- [x] Pages: Professors (filters + cards), Professor detail, My profile (professor)
- [x] Tests: filters, a professor can only edit themselves
- **Check:** browse, filter and edit a profile in the UI ✅ (screenshots checked as a student and as a professor)

## Phase 5: Appointments
- [x] Routes: create, mine, cancel, approve, reject, complete
- [x] Rules R1–R6 enforced
- [x] Pages: request form on Professor detail, My appointments, Requests (professor)
- [x] Skill: `api-tester`
- [x] Tests: each rule, including double-booking (409) and a wrong professor approving (403)
- **Check:** the full booking flow in the UI + an `api-tester` log ✅ (15/15 live checks, screenshots for both roles)

## Phase 6: Reviews
- [x] Routes: create a review, list reviews; average rating in the professor list and detail
- [x] UI: review form in My appointments, reviews on Professor detail (and on the professor's My profile)
- [x] Tests: R7 (only after completed, only once): 18 new, 86 total pass
- [x] `api-tester` extended with review checks (20/20 live)
- **Check:** leave a review and see the rating change ✅ (4.5★ from 2 reviews, in the browser and via api-tester)

## Phase 7: Chatbot
- [x] Matching function (section 6 of the spec, extended with days, "free" and "best rated")
- [x] `gemini.py` using `google-genai`, reading the key and model from `.env`; fallback on any error (default model `gemini-3.5-flash-lite`)
- [x] Route `/api/chat`, Chatbot page with "Book" buttons
- [x] Skill: `gemini-check`
- [x] R9 privacy: emails and phone numbers are removed from chat messages before matching or Gemini (`privacy.py`), and the student is told
- [x] Tests: matching (unit), fallback when Gemini fails (Gemini mocked), PII removal: 41 new, 128 total
- **Check:** ask a question → AI reply + professor cards; also try it with the key removed ✅ (tested by you, 2026-11-04)

## Phase 8: Polish and final checks
- [x] Clean, simple styling; loading and error messages (every data page has both)
- [x] Skill: `spec-sync` → fix any gaps (57 ✅, 2 stale spec lines fixed; `output-reports/SPEC_SYNC.md`)
- [x] `security-review` + `code-review` → fix the findings (done by hand, no git repo; weak-JWT-secret warning added; `output-reports/SECURITY_REVIEW.md`)
- [x] `folder-report` for the final project summary (`output-reports/FOLDER_REPORT.md`)
- [x] README: install, run, demo accounts and an 8-step demo script
- [x] Clean-up (at your request): test data and unused files removed
- **Check:** the full demo script from `intent.md` in under 5 minutes ✅ (tested by you, 2026-11-10)


## Phase 9: Admin
- [x] Spec + intent: admin role (F16–F20, R10)
- [x] Admin account from `.env` (created/updated at startup); `admin` allowed in the users table
- [x] Routes: admin login; list, add (with slots), delete, reset password, add slot
- [x] Pages: Admin login, Manage professors
- [x] Tests: admin only (R10), add creates login + profile, delete in the safe order, student login never deleted: 27 new, 150 total
- [x] Admin: view details, see/edit/remove slots (F20): 7 more tests, 157 total
- [x] Payment requests in professor notes: refused + reported to the admin (F21, R11): 25 more tests, 199 total
- [x] Log history for the admin (F22); reviewed reports leave the Reports list; duplicate reports merged; dollars detected: 10 more tests, 209 total
- [x] Stricter contact-details check (6+ digits, partial emails, provider words); every blocked attempt reported to the admin: 19 more tests, 228 total
- [x] Chatbot: AI understanding when the rules don't understand (synonyms like "pointers" → C++, "list of subjects"), Gemini frames the answer: 12 more tests, 250 total
- [x] 30-minute sessions inside each slot (F8, R5): several students per slot, double-booking checked per session, booked sessions greyed out, new `GET /api/appointments/taken`; older bookings keep their whole slot: 10 more tests, 260 total
- [x] Students clear past appointments (one, or all) from their own list (F9); hidden for them only, nothing deleted: 5 more tests, 265 total
- **Check:** log in as admin → add a professor → log in as that professor ✅ (tested by you, 2026-11-10)

---

## What you need before Phase 1
- PostgreSQL installed and running, with a username and password you know
- Node.js 18+ and Python 3.10+
- A free Gemini API key from Google AI Studio (you'll paste it into `backend/.env` yourself; I won't read that file)
