# backend/tests/: automatic tests

Each `test_*.py` file checks one area of the backend. Run all of them from `backend/`:
```powershell
.\venv\Scripts\python.exe -m pytest -q
```

| File | Checks |
|---|---|
| `conftest.py` | Shared setup: a rolled-back database session (tests never leave data behind), an API `client`, `make_professor` / `make_student` factories, and `auth_header()` to log in. Also blanks the Gemini key for every test, so tests never use the real free-tier quota |
| `test_professors.py` | Listing and filters, profile detail, editing your own profile, adding and removing slots (overlap 409, wrong role 403) |
| `test_health.py` | The server starts and `/health` answers `{"status": "ok"}` |
| `test_passwords.py` | Passwords are hashed and can be checked |
| `test_auth.py` | Sign-up, login, `/me`, bad input (400), taken username (409), wrong password (401), role checks (403) |
| `test_appointments.py` | The booking flow and every rule: students only (R1), right professor (R2), available (R3), valid date (R4), 30-minute sessions (two students per slot, wrong times refused, booked times list), no double-booking of a session (R5), status order (R6), cancel, clear past appointments (one or all; only the student stops seeing them) |
| `test_matching.py` | Chatbot matching rules with no database (incl. checking Gemini's understanding: unknown subjects dropped, "tomorrow"): keywords, days, "free", "best rated", languages, whole-word matching, the fallback list, top 5 |
| `test_admin.py` | Admin: separate logins (F16), admin only (R10), add professor with linked login + slots (F17), delete in the safe order and never a student's login (F18), reset password (F19), add/change/remove slots incl. overlaps and booked slots (F20), admin account from `.env` |
| `test_activity_log.py` | Log history (F22): every step and report logged newest first, filters, names kept after a professor is deleted, older appointments filled in once, admin only |
| `test_moderation.py` | Reports (F21): contact details in bookings, reviews and notes, and payment requests in notes (R11), are refused and reported with the details hidden; spotted ("2000rs", fee, UPI …) but not "pay attention" or "electric charge"; refused, reported, request stays pending; admin sees and reviews reports |
| `test_privacy.py` | Emails and phone numbers (+91, spaces, dashes, brackets) are removed from chat messages; dates, times and course codes are left alone (R9) |
| `test_chatbot.py` | `/api/chat` with Gemini faked (incl. step 4b: synonyms mapped to real subjects, made-up subjects dropped, list of subjects from the database, one request for off-topic, rules first): AI reply, F15 fallback, no-match message, emails/phones never reach Gemini (R9), students only, bad input; and `gemini.py` returning nothing on errors, plus what goes into the prompt |
| `test_reviews.py` | Reviews: create (F12), list newest first (F13), students only (R1), only your own completed appointment and only once (R7), rating 1–5, comment length, and the average rating changing |
| `test_database.py` | The real tables reject bad data: unknown role, duplicate username, invalid slot, double-booking (R5), rating outside 1–5, a second review (R7); tables live in `cqa_project` |
