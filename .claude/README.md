# .claude/: Claude Code setup for this project

Claude Code reads this folder automatically **when VS Code / Claude Code is opened in the `College Query Assistant` folder**.

## Hooks: automatic checks (you don't call them)
Configured in `settings.json`. The scripts are in `hooks/`.

| Hook script | Runs… | What it does |
|---|---|---|
| `protect_env.py` | before Claude reads or edits a file | Blocks access to `.env` (your secrets). `.env.example` is fine |
| `secret_scan.py` | before Claude edits a file | Blocks code containing a Gemini key, a real DB password or a hard-coded JWT secret |
| `block_dangerous.py` | before Claude runs a terminal command | Blocks deleting folders, dropping databases, force-pushing git, and printing `.env` |
| `py_check.py` | after Claude edits a `.py` file | Catches syntax errors and a missing purpose comment |
| `tests_on_stop.py` | when Claude finishes a turn | If backend code changed, runs `pytest`. Failing tests mean Claude must fix them first |
| `phase_banner.py` | when a session starts | Shows the current phase from `docs/plan.md` |
| `hook_utils.py` | (helper) | Shared code the hooks use |

`.last_green_run` (created automatically) remembers when the tests last passed.
To see or switch off hooks, type `/hooks` in Claude Code.

## Everything that gets blocked (one list)
**Keep this list up to date:** every new blocking rule gets a row here.

### A. Blocked while coding (by the hooks above)
| What is blocked | Hook |
|---|---|
| Reading, printing or editing `.env` (only `.env.example` may be touched) | `protect_env.py`, `block_dangerous.py` |
| Code containing a Gemini key, a real DB password or a hard-coded JWT secret | `secret_scan.py` |
| Deleting folders, dropping databases, force-pushing git | `block_dangerous.py` |
| Finishing a turn while backend tests fail | `tests_on_stop.py` |

### B. Blocked in the app (for students, professors and the admin)
Hooks can't do these: they only watch Claude, not the website. So each rule lives in the backend (it always applies), and most also have a check in the browser that shows the message straight away.

| What is blocked | What the user sees | Enforced in (backend) | Instant check (browser) |
|---|---|---|---|
| **Contact details in saved text:** a run of 6+ digits (`9882218`, `98 82 21 8`), a full or partial email (`a@b.com`, `riya@`, `@yahoo.com`), or gmail/yahoo/hotmail/outlook/"dot com". Checked in booking subject/topic/description, review subject/topic/comment, professor's note (R9). Real dates are fine | Amber warning while typing; if sent anyway: "Please remove phone numbers, email addresses or long numbers… This was reported to the admin." Not saved; **reported to the admin** with the details hidden | `app/privacy.py` + `app/reports.py` (`check_text`), called from the appointments and reviews routers | `src/privacy.js` (warning only, so attempts reach the admin) |
| **Professor's note asking for payment** ("2000rs", "₹500", "$50", fee, UPI, cash, "will charge" …) (R11) | Amber warning while typing; if sent anyway: "Notes can't ask students for payment. This was reported to the admin." Not sent; **reported to the admin** | `app/moderation.py` + `app/reports.py` (`check_text`) | `src/moderation.js` (warning only) |
| **Chat message that isn't a study question:** money talk, only a greeting, or off-topic (spec section 6) | Not blocked: a short reply saying what the assistant can help with, **no professor cards**, suggestion buttons | `app/routers/chatbot.py` (money/greeting without Gemini), `app/gemini.py` (`OFF_TOPIC:` rule) | – |
| Contact details in a **chat message** (R9), same rules as above | Not blocked: **removed** before matching and Gemini, with a 🔒 note (nothing is saved, so nothing is reported) | `app/privacy.py` + `app/routers/chatbot.py` | – |
| Full name with digits or symbols (only letters, spaces, `.` `'` `-`) | "Invalid name: use letters only ..."; button disabled | `app/schemas.py` (`SignupIn`) | `pages/Signup.jsx` |
| Username not 3–30 letters/digits/`_`, or already taken | Error / "That username is already taken" | `app/schemas.py`, `app/routers/auth.py`, `app/routers/admin.py` | input `pattern` |
| Password shorter than 8 (or longer than 72) characters | Error | `app/schemas.py` | input `minLength` |
| Wrong login, or the wrong login page (admin ↔ normal) | "Invalid username or password" (never says which part was wrong) | `app/routers/auth.py` (`check_login`) | – |
| Wrong role: only students book/review/chat (R1); professors act only on their own requests (R2); only the admin manages professors (R10) | "Only students can do this" / "This page is only for …" | `app/auth.py` (`require_role`), each router | `components/RequireRole.jsx` |
| Booking an unavailable professor (R3) | "This professor isn't taking requests right now" | `app/routers/appointments.py` | `components/BookingForm.jsx` |
| Past date, or a date on the wrong weekday (R4) | Error | `app/routers/appointments.py` | only valid dates offered |
| Double-booking a slot and date (R5) | "That slot is already booked on this date" | `app/routers/appointments.py` + database index | – |
| Steps out of order, e.g. completing a rejected request (R6) | "You can't … an appointment that is …" | `app/routers/appointments.py` (`ALLOWED_FROM`) | buttons shown only when allowed |
| Reviewing before completion, someone else's session, or twice (R7); rating outside 1–5 | Error | `app/routers/reviews.py` + database | button shown only once, when allowed |
| Overlapping slots on the same day | "This slot overlaps one already there" | `app/routers/professors.py` (`check_no_overlap`) | – |
| Changing or removing a slot that already has appointments | "This slot has appointments, so it can't be changed/removed" | `app/routers/professors.py` (`unused_slot`) | – |
| Admin deleting a login that isn't a professor's | Only the profile is removed; the student account is kept | `app/routers/admin.py` (`delete_professor`) | warning shown on that row |
| Empty or too-long text (chat 500, description 1000, comment/note 500) | Error / box stops typing | `app/schemas.py` | input `maxLength` |
| Weak `JWT_SECRET`, or missing/bad admin settings in `.env` | Warning in the backend terminal at startup | `app/main.py`, `app/admin_account.py` | – |

## Skills: jobs you can ask for
Each skill is a folder with a `SKILL.md` (step-by-step instructions). Ask in plain words, e.g. "start the app", or type `/start-app`.

| Skill | Use it to… | Added in |
|---|---|---|
| `start-app` | Start the backend and frontend and check they respond | Phase 1 |
| `add-feature` | Add a feature the project's way (router + page + tests + docs) | Phase 1 |
| `review-changes` | Review just-changed files against the spec before calling a task done | Phase 1 |
| `folder-report` | Copy of your earlier skill (now also skips `venv/`): file counts and sizes for a folder | Phase 1 |
| `phase-done` | Mark a finished phase in `docs/plan.md` (tick the boxes, progress log, current phase) | Phase 3 |
| `write-tests`, `pii-check` | Write pytest tests; scan for personal data or secrets leaking | Phase 3 |
| `api-tester` | Run the full booking flow against the live API with a throwaway student; asks before cleaning up | Phase 5 |
| `gemini-check` | One tiny live request to check the Gemini key and model; explains 400/404/429 errors in plain words (never shows the key) | Phase 7 |
| `spec-sync` | Check the whole app against `docs/spec.md` | Phase 8 |
