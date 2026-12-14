# Spec: College Query Assistant

> **What this file is:** the exact rulebook for **what** the app does: every feature (F1, F2 …), every rule (R1, R2 …), the database tables, the API addresses and the screens.
> When I write code, I follow this file. The `review-changes` and `spec-sync` skills check the code against it, so update this file first whenever we change a feature.

---

## 1. Tech stack
| Part | Choice |
|---|---|
| Frontend | React + Vite (plain CSS, no UI library) |
| Backend | FastAPI (Python 3.10+), SQLAlchemy, Pydantic |
| Database | PostgreSQL (also inspected through the Postgres MCP server) |
| Login | Username + password, bcrypt hashing, JWT token |
| Chatbot AI | Google Gemini, free tier, via the `google-genai` SDK |
| Config | `python-dotenv` reading `backend/.env` |
| Tests | pytest (unit + integration) |

---

## 2. Roles
- **Student:** can sign up themselves.
- **Professor:** account created by the admin (F17); cannot sign up through the app.
- **Admin:** exactly one account. Its username and password come from `ADMIN_USERNAME` / `ADMIN_PASSWORD` in `backend/.env`; the backend creates it (or updates its password) when it starts, storing only a bcrypt hash. Logs in only on the admin login page.

Each user has exactly one role.

---

## 3. Features

### 3.1 Login
- **F1 Sign up (students only):** username (3–30 characters, letters, digits and `_`, unique), full name, password (at least 8 characters). The first letter of each word of the full name is made a capital as the student types, and again when saved ("sidhant suri" → "Sidhant Suri"); the other letters stay as typed. The name may only contain letters (any language), spaces and `.` `'` `-`; a digit or other symbol shows "Invalid name" straight away and the backend refuses it (400).
- **F2 Log in:** username + password → JWT token (valid for 8 hours).
- **F3 Log out:** the frontend forgets the token.
- Wrong login shows "Invalid username or password" (it never says which one was wrong).

### 3.2 Professors
- **F4 List professors** with filters: department, language, available only, and a text search (name or specialization).
- **F5 Professor detail page:** all profile fields, weekly schedule, average rating, and reviews.
- **F6 Professor edits own profile:** name, qualification, specialization, department, languages, availability on or off. Every change is saved straight to the database (a changed name also updates the login account's name), and a centred "Changes saved successfully" pop-up confirms it.
- **F7 Professor edits own weekly schedule:** add or remove slots (day of week + start time + end time). Slots on the same day can't overlap (409), and a slot that already has appointments can't be removed (409). In the UI, start and end times are picked on a scrolling wheel in 30-minute steps (16:00, 16:30, 17:00 …).

Professor fields: **name, qualification, area of specialization, department, schedule, availability, languages.**

### 3.3 Appointments
- **F8 Student requests an appointment:** choose professor → slot → date → **30-minute session** inside that slot, and fill in the subject, topic and a short description. Status starts as **pending**. Under the heading "I need help with", **subject** is picked from the professor's own specialization subjects, and **topic** from 3–4 syllabus chapters for that subject (kept in `frontend/src/syllabus.js`), plus "Other (type it)". A subject with no chapters listed gets a text box. The API still accepts any subject and topic text.
  **Sessions:** a slot is split into 30-minute sessions from its start time (10:00–12:00 → 10:00–10:30, 10:30–11:00, 11:00–11:30, 11:30–12:00), so several students can book the same slot on the same date at different times. Leftover minutes shorter than 30 aren't bookable, and a slot shorter than 30 minutes is one session. Booked sessions are shown in red with "(booked)" and can't be picked, and on today's date, sessions that have already started aren't offered (the API refuses them too). If the API gets no session, it uses the slot's first one.
- **F9 Student sees their appointments** with their status, and can **cancel** a request while it is still pending. Upcoming shows the soonest first; Past shows the most recent first (the professor's Past tab too). On the Past tab, the student can remove one appointment (its small **⋮** menu → **Delete**) or all of them (**Clear all**); each asks in a centred pop-up first. Clearing only hides it from the student's own list: nothing is deleted, and the professor's lists, reviews and the admin's log history keep it. Only `completed`, `rejected` and `cancelled` appointments can be cleared (409 otherwise).
- **F10 Professor sees incoming requests** (pending first) and can **approve** or **reject**, with an optional note.
- **F11 Professor marks an approved appointment as completed** after the consultation.

Status flow:
```
pending ──approve──► approved ──complete──► completed
   │
   ├──reject──► rejected
   └──cancel (student)──► cancelled
```

### 3.4 Reviews
- **F12 Student reviews a completed appointment:** rating 1–5, subject, topic, and an optional comment (max 500 characters). Subject and topic are pre-filled from the appointment.
- **F13 Reviews show on the professor's page**, with the average rating, newest first.

### 3.6 Admin
- **F16 Admin login:** a separate page (`/admin/login`). The normal login refuses the admin, and the admin login refuses everyone else, both with the usual "Invalid username or password".
- **F17 Add a professor:** name, username, starting password, qualification, specialization, department, languages, availability, and optionally first weekly slots. The login account and the profile are created together, correctly linked.
- **F18 Delete a professor:** removes their appointments (and those appointments' reviews), slots, profile and their login. A login that isn't a professor login (e.g. a student account linked by mistake) is never deleted. The admin confirms first.
- **F19 Reset a professor's password** (at least 8 characters).
- **F20 Manage a professor's time slots:** see their current slots, add one, change one's day or times, or remove one. Same rules as F7: no overlaps on the same day, and a slot that already has appointments can't be changed or removed (409), because those bookings depend on it.
- **F21 Blocked messages are reported:** contact details (R9) in any saved text, and payment requests in a professor's note, are refused and saved as a report showing who wrote it (student or professor), for which professor and request, the text with contact details hidden, and when. **Payment requests:** if a professor's approve/reject note asks the student for money (an amount like "2000rs", "₹500", "Rs. 300", "$50", "2000 dollars", or words like fee, payment, UPI, Paytm, GPay, cash, money, bribe, charge), the note is **not sent** (400: "Notes can't ask students for payment. This was reported to the admin.") and a report is saved. The form warns while typing. The admin page has a **Reports** list (professor, request, the note, when) with **Mark as reviewed**; a reviewed report leaves the list (it stays in the log history). The same note sent again for the same request is reported only once.
- **F22 Log history (admin):** one list of everything that happened, newest first, each with its date and time: appointments requested, approved, rejected, completed and cancelled; reports made and reviewed. Each entry shows the student, professor, request (subject: topic, session date) and any note. Filters: All / Appointments / Reports. Entries keep their names even if a professor is deleted later. Appointments made before the log existed are filled in once from their saved dates (when requested, plus their current status).
- The admin page lists every professor with username, department, availability and number of slots. **View details** shows their full profile (username, qualification, specialization, department, languages, availability) and their weekly slots.

### 3.5 Chatbot
- **F14 Student describes the help they need** in free text. The conversation stays while the student moves between pages, until they log out or refresh the page. It is kept only in the open page's memory: never saved in the browser or the database.
- The backend finds matching professors (see section 6), then asks Gemini to write a short, friendly suggestion **using only those professors**.
- The reply shows Gemini's text plus professor cards with a "Book" button.
- **F15 Fallback:** if Gemini isn't configured, fails or hits the free-tier limit, the cards still show with a plain message ("Here are professors who match your request").

---

## 4. Business rules (the backend must enforce these)
| # | Rule |
|---|---|
| R1 | Only students can create appointments and reviews. |
| R2 | Only professors can approve, reject or complete, and **only their own** appointments. |
| R3 | A booking is allowed only if the professor is **available** (`is_available = true`). |
| R4 | The chosen date must be **today or later**, and its weekday must match the slot's day. |
| R5 | No double-booking: two `pending` or `approved` appointments in the same slot on the same date can't overlap in time. Each 30-minute session can be booked once; older bookings that cover the whole slot block every session in it. |
| R6 | Status changes must follow the status flow in 3.3 (for example, a rejected appointment can't be completed). |
| R7 | A review needs an appointment that is `completed` and belongs to the student, and **only one review per appointment** is allowed. |
| R8 | Passwords are stored only as bcrypt hashes. Passwords, tokens and the Gemini key are never logged or returned. |
| R9 | No email addresses or phone numbers are collected or stored. "Contact details" means: a full or partial email (`a@b.com`, `riya@`, `@yahoo.com`), an email-provider word (gmail, yahoo, hotmail, outlook, rediffmail, icloud, protonmail, "dot com"), or a run of **6 or more digits** (spaces, dots or dashes between them don't count; real dates like `2026-10-30` or `30/10/2026` are fine). The chatbot removes them from a message before matching or Gemini and tells the student. Text that **is** saved (booking subject, topic, description; review subject, topic, comment; the professor's note) with contact details is **refused** (400: "Please remove phone numbers, email addresses or long numbers. Describe your doubt in words. This was reported to the admin.") and **reported to the admin** (with the details hidden). The form warns while typing but lets you press the button, so attempts reach the admin. |
| R10 | Only the admin can use the admin routes, and the admin can't book, review, approve or use the chatbot. |
| R11 | Professors can't ask students for payment in their notes: the note is refused and the attempt is reported to the admin (F21). |

---

## 5. Data model (PostgreSQL)

All tables live in their own schema, **`cqa_project`**, inside the `college_query` database, never in `public`. The schema name comes from `DB_SCHEMA` in `.env` (default `cqa_project`) and is created automatically on startup. In SQL, write table names as `cqa_project.users`, `cqa_project.professors`, and so on.

**users**
| column | type | notes |
|---|---|---|
| id | serial PK | |
| username | varchar(30) unique | |
| password_hash | varchar | bcrypt |
| full_name | varchar(100) | |
| role | varchar | `student`, `professor` or `admin` |
| created_at | timestamp | |

**professors**
| column | type | notes |
|---|---|---|
| id | serial PK | |
| user_id | FK → users.id, unique | |
| name | varchar(100) | |
| qualification | varchar(150) | for example "PhD in Computer Science" |
| specialization | varchar(200) | area of specialization |
| department | varchar(100) | |
| languages | text[] | for example `{English, Hindi}` |
| is_available | boolean | default true |

**schedule_slots**
| column | type | notes |
|---|---|---|
| id | serial PK | |
| professor_id | FK → professors.id | |
| day_of_week | int | 0 = Monday … 6 = Sunday |
| start_time | time | |
| end_time | time | must be after start_time |

**appointments**
| column | type | notes |
|---|---|---|
| id | serial PK | |
| student_id | FK → users.id | |
| professor_id | FK → professors.id | |
| slot_id | FK → schedule_slots.id | |
| requested_date | date | |
| start_time, end_time | time | The booked 30-minute session inside the slot (bookings made before sessions existed keep the whole slot's times). One active booking per slot + date + start time (R5) |
| help_type | varchar | `exam` or `subject`. No longer asked in the form; the API defaults it to `subject` (kept so older requests stay valid) |
| subject | varchar(100) | |
| topic | varchar(150) | |
| description | text | max 1000 characters |
| status | varchar | `pending`/`approved`/`rejected`/`completed`/`cancelled` |
| professor_note | text | optional |
| cleared_by_student | boolean | default false. True once the student clears it from their Past list (F9); it's hidden from them only |
| created_at, updated_at | timestamp | |

**reviews**
| column | type | notes |
|---|---|---|
| id | serial PK | |
| appointment_id | FK → appointments.id, **unique** | one review per appointment |
| student_id | FK → users.id | |
| professor_id | FK → professors.id | |
| rating | int | 1–5 |
| subject | varchar(100) | |
| topic | varchar(150) | |
| comment | text | optional, max 500 characters |
| created_at | timestamp | |

**reports** (Phase 9)
| column | type | notes |
|---|---|---|
| id | serial PK | |
| professor_id | FK → professors.id | who wrote the note |
| appointment_id | FK → appointments.id, optional | the request it was for (empty for a booking that was refused) |
| user_id | FK → users.id | who wrote it (student or professor) |
| context | text | e.g. "Booking request: SQL: Joins" |
| reason | varchar | `payment` or `contact_details` |
| message | text | the refused text, with contact details hidden |
| reviewed | boolean | default false; set by the admin |
| created_at | timestamp | |

**activity_log** (Phase 9)
| column | type | notes |
|---|---|---|
| id | serial PK | |
| kind | varchar | `requested`, `approved`, `rejected`, `completed`, `cancelled`, `reported`, `report_reviewed` |
| appointment_id | int | the request (no link, so the entry stays if the request is deleted) |
| professor_name, student_name | varchar(100) | copied at the time, so they stay readable |
| subject, topic | varchar | the request's subject and topic |
| session_date | date | the requested session date |
| detail | text | the professor's note, or the reported message (no emails/phones) |
| created_at | timestamp | when it happened |

---

## 6. Chatbot matching
**Our code decides which professors to show, from the database. Gemini only writes the friendly reply about them**, so it can't invent professors or ratings, and the cards still work when Gemini is down (F15).

0. **Privacy first (R9):** replace emails with `[email removed]` and phone numbers (10–13 digits, with or without +, spaces, dashes or brackets) with `[phone removed]`. Only this cleaned message is used from here on.
0b. **Not a study question (no Gemini call, no cards):** if the message asks about money or payment (same patterns as R11) the reply is "Help sessions in this app are free, and payments aren't part of it…" with an example question; if it's only a greeting or filler ("hello", "thanks") the reply explains what to ask. Both show the suggestion buttons.
1. **Words:** lower-case the message and split it into words. Drop common filler words ("i", "need", "help", "with", "the", "my", "who", "is", …).
2. **What the student is asking for:**
   - **Availability:** "free", "available", "now", "slot" → only professors with `is_available = true`.
   - **A day:** "monday" … "sunday", "today", "tomorrow" → only available professors with a slot on that day.
   - **Ratings:** "best", "top", "rated", "rating", "ratings", "review", "reviews", "highest" → sort by average rating (highest first; professors with no reviews last).
3. **Score each professor:** +3 for each keyword found in their `name`, +2 for each found in `specialization`, +1 for each found in `department`, and +1 if a language they speak is mentioned.
4. **Choose who to show:**
   - Keep professors with a score above 0 who also pass the availability and day filters.
   - If nobody scores above 0 but the student asked about availability, a day or ratings ("who is free on Friday?", "best rated professor?"), keep **everyone** who passes the filters.
   - Order: available first, then score, then rating. For a ratings question: available first, then rating, then number of reviews, then score.
   - Keep the **top 5**. If the list is empty, show the available professors with an "I couldn't find an exact match" message.
4b. **When the rules don't understand the question (AI understanding, F14):** if the rules find no professor whose name, subject or department matches, and the message isn't a greeting or money talk, Gemini is asked **once** to understand it and answer in a fixed JSON shape: `kind` (`find_professor`, `list_subjects`, `list_departments`, `list_languages` or `off_topic`), `subjects` (chosen **only** from the subjects that exist in the database, e.g. "pointers" → C++, "chmod" → Linux), `day`, `available_only`, `best_rated`, `language`, and for `off_topic` a short polite reply. Our code checks every value (unknown subjects are dropped) and then:
   - `find_professor` → matches professors with those subjects/filters (steps 3–4) and continues to step 5;
   - `list_subjects` / `list_departments` / `list_languages` → reads the real list from the database (with the professors for each), and Gemini frames the answer from that list (no professor cards);
   - `off_topic` → shows Gemini's short reply (no cards, no second request).
   If this understanding step fails, the app carries on with the rules as before. Messages the rules already understand use **one** Gemini request; only the others use two.
5. **Prompt to Gemini:** the student's message plus, for each chosen professor: name, specialization, department, languages, availability, average rating and review count, and weekly slots. Instructions: *recommend only from this list, under 120 words, friendly tone, mention days and times or ratings when the student asked about them, never invent ratings or times, suggest what to ask in the session; if the message isn't about getting study help, start the reply with `OFF_TOPIC:` and only say politely what you can help with.* If the reply starts with `OFF_TOPIC:`, that marker is removed and **no professor cards are shown**.
6. **Response:** `{ reply: string, professors: [...], used_ai: true|false, removed_personal_info: true|false, off_topic: true|false }`. `off_topic` = the message wasn't a study question (step 0b or `OFF_TOPIC:`): no cards, and the "Simple reply" note isn't shown.

---

## 7. API endpoints
All endpoints start with `/api`, except `/health`. 🔒 = needs a token. (S) = student only. (P) = professor only. (A) = admin only.

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/health` | anyone | Health check |
| POST | `/api/auth/signup` | anyone | Student sign up (F1) |
| POST | `/api/auth/login` | anyone | Log in → token (F2) |
| GET | `/api/auth/me` | 🔒 | Current user and role |
| GET | `/api/professors` | 🔒 | List with filters `department`, `language`, `available`, `q` (F4) |
| GET | `/api/professors/{id}` | 🔒 | Detail + schedule + average rating (F5) |
| PUT | `/api/professors/me` | 🔒 (P) | Edit own profile (F6) |
| POST | `/api/professors/me/slots` | 🔒 (P) | Add a slot (F7) |
| DELETE | `/api/professors/me/slots/{slot_id}` | 🔒 (P) | Remove a slot (F7) |
| POST | `/api/appointments` | 🔒 (S) | Request an appointment (F8), with an optional session `start_time` |
| GET | `/api/appointments/taken?slot_id=&date=` | 🔒 | Busy times in a slot on a date (start and end only, no names) so booked sessions can be greyed out (F8) |
| GET | `/api/appointments/mine` | 🔒 | Student: own requests. Professor: incoming requests (F9, F10) |
| POST | `/api/appointments/{id}/cancel` | 🔒 (S) | Cancel a pending request (F9) |
| POST | `/api/appointments/{id}/clear` | 🔒 (S) | Hide one past appointment from my list (F9) |
| POST | `/api/appointments/clear-past` | 🔒 (S) | Hide all my past appointments → `{"cleared": n}` (F9) |
| POST | `/api/appointments/{id}/approve` | 🔒 (P) | Approve, with optional note (F10) |
| POST | `/api/appointments/{id}/reject` | 🔒 (P) | Reject, with optional note (F10) |
| POST | `/api/appointments/{id}/complete` | 🔒 (P) | Mark completed (F11) |
| POST | `/api/reviews` | 🔒 (S) | Create a review (F12) |
| GET | `/api/professors/{id}/reviews` | 🔒 | List reviews (F13) |
| POST | `/api/chat` | 🔒 (S) | Chatbot (F14, F15) |
| POST | `/api/auth/admin-login` | anyone | Admin log in → token (F16) |
| GET | `/api/admin/professors` | 🔒 (A) | All professors with username and slot count |
| POST | `/api/admin/professors` | 🔒 (A) | Add a professor: login + profile + optional slots (F17) |
| DELETE | `/api/admin/professors/{id}` | 🔒 (A) | Delete a professor (F18) |
| POST | `/api/admin/professors/{id}/password` | 🔒 (A) | Reset password (F19) |
| POST | `/api/admin/professors/{id}/slots` | 🔒 (A) | Add a slot (F20) |
| PUT | `/api/admin/professors/{id}/slots/{slot_id}` | 🔒 (A) | Change a slot's day or times (F20) |
| DELETE | `/api/admin/professors/{id}/slots/{slot_id}` | 🔒 (A) | Remove a slot (F20) |
| GET | `/api/admin/reports` | 🔒 (A) | Reported notes, newest first (F21) |
| POST | `/api/admin/reports/{id}/review` | 🔒 (A) | Mark a report as reviewed (F21) |
| GET | `/api/admin/log` | 🔒 (A) | Log history, newest first (F22) |

Errors use FastAPI's standard `{ "detail": "message" }`, with the codes 400 (bad input), 401 (not logged in), 403 (wrong role or not yours), 404 (not found) and 409 (conflict, for example a double-booking or a second review).

---

## 8. Screens (React)
| Page | Who | Contents |
|---|---|---|
| Home | anyone | Landing page: what the app does, links to log in and sign up, backend status |
| Login | anyone | Username, password, link to sign up |
| Sign up | anyone | Student sign-up form |
| Professors | student | Filters + professor cards (name, department, specialization, languages, availability badge, rating) |
| Professor detail | student | Full profile, schedule, reviews, "Request appointment" form |
| Chatbot | student | Chat box, AI reply, matched professor cards with "Book" |
| My appointments | student | List with status badges; Cancel (pending); Leave review (completed) |
| Requests | professor | Incoming list; Approve / Reject (with note) / Mark completed |
| My profile | professor | Edit profile, availability toggle, manage schedule slots, see own reviews |
| Admin login | anyone | Separate login page for the admin (linked under the normal login) |
| Log history | admin | Every appointment and report event, newest first, with date and time; filters All / Appointments / Reports |
| Manage professors | admin | Professor list; Add professor form; **Reports** (payment requests in notes, Mark as reviewed); per professor: View details / Hide details (profile, slots with Edit and Remove, Add a slot), Reset password, Delete |

The top bar shows the app name, the links for the current role, the user's name and Log out.

---

## 9. Configuration (`backend/.env`, never committed)
| Key | Example |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://user:password@localhost:5432/college_query` |
| `DB_SCHEMA` | `cqa_project` (optional; the schema that holds all the tables) |
| `GEMINI_API_KEY` | (from Google AI Studio) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` (free tier; `gemini-3.8-flash` also works). Checked 2026-10-28 |
| `JWT_SECRET` | a long random string |
| `ADMIN_USERNAME` | e.g. `admin` (the one admin account) |
| `ADMIN_PASSWORD` | at least 8 characters; change it here and restart to change the admin's password |
| `FRONTEND_ORIGIN` | `http://localhost:5173` (for CORS) |

`frontend/.env`: `VITE_API_URL=http://localhost:8000`

---

## 10. Demo data
- Added directly to the database with SQL: 5 professors across departments (Data Science, Information Technology, Computer Science, Artificial Intelligence), with varied languages and schedule slots, and 2 students.
- Professor passwords are stored as bcrypt hashes like everyone else's.
- Demo passwords are listed only in `README.md` and are clearly marked as demo-only.
