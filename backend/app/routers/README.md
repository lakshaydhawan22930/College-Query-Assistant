# backend/app/routers/: the API endpoints, one file per area

| File | Endpoints | Phase |
|---|---|---|
| `auth.py` | `POST /api/auth/signup` (student sign-up), `POST /api/auth/login` (students, professors), `POST /api/auth/admin-login` (admin only), `GET /api/auth/me` | 3, 9 |
| `professors.py` | `GET /api/professors` (filters: department, language, available, q), `GET /api/professors/{id}`, `PUT /api/professors/me`, `POST`/`DELETE /api/professors/me/slots` | 4 |
| `appointments.py` | `POST /api/appointments` (request a 30-minute session inside a slot), `GET /api/appointments/taken` (booked times, no names), `GET /api/appointments/mine`, `POST /{id}/cancel`, `POST /{id}/clear` and `POST /clear-past` (student hides past ones from their list), `/approve`, `/reject`, `/complete`. Enforces rules R1–R6 | 5 |
| `reviews.py` | `POST /api/reviews` (student reviews a completed appointment), `GET /api/professors/{id}/reviews` (newest first). Enforces rules R1 and R7 | 6 |
| `admin.py` | Admin only (R10): `GET`/`POST /api/admin/professors` (list, add with login + slots), `DELETE /{id}` (safe order), `POST /{id}/password`, `POST`/`PUT`/`DELETE /{id}/slots` (add, change, remove; booked slots are locked), `GET /reports`, `POST /reports/{id}/review`, `GET /log` (log history, `?group=appointments` or `reports`) | 9 |
| `chatbot.py` | `POST /api/chat` (students only): emails/phones removed first (R9), matching picks the professors, Gemini writes the reply, plain reply if Gemini fails (F14, F15) | 7 |
