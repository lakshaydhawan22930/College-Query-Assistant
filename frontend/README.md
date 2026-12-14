# frontend/: the website (React + Vite)

What students and professors see in the browser. It never talks to the database directly; it always asks the backend through `src/api.js`.

| File or folder | What it does |
|---|---|
| `package.json` | The list of JavaScript packages, plus the `npm run dev` / `npm run build` commands |
| `vite.config.js` | Settings for Vite, the tool that serves the site at http://localhost:5173 |
| `index.html` | The single HTML page; React fills it in |
| `.env.example` | The backend address. Copy it to `.env` (no secrets here) |
| `node_modules/` | Packages installed by `npm install`. Don't edit them |

## `src/`
| File | What it does |
|---|---|
| `main.jsx` | Starts React and turns on page routing |
| `App.jsx` | The layout: the top bar plus which page shows at which address |
| `api.js` | **The only place that calls the backend.** It adds the login token and turns errors into messages |
| `auth.jsx` | Remembers who is logged in (`useAuth()`), handles log in and log out, and decides where each role lands |
| `styles.css` | The design system: colours, buttons, forms, cards, and the layout of each page |
| `chatSession.jsx` | Keeps the chatbot conversation while moving between pages; cleared on log out or refresh (memory only, never saved) |
| `privacy.js` | Spots contact details (6+ digits, full/partial emails, email-provider words) to warn while typing (rule R9) |
| `moderation.js` | Spots professor notes asking for payment, to warn while typing (rule R11) |
| `syllabus.js` | 3–4 syllabus chapters per subject (Linux, Java, NLP, …) for the Topic dropdown in the booking form. Add a line here when a professor teaches a new subject |
| `schedule.js` | Day names and friendly times ("14:00" → "2:00 PM"), and a slot's 30-minute sessions |
| `components/TopBar.jsx` | The navigation bar at the top of every page |
| `components/RequireRole.jsx` | Guards pages: sends you to Login if logged out, and shows "Not allowed" for the wrong role |
| `components/PageLayout.jsx` | Standard page: campus-photo banner with the title, plus the content area |
| `components/AuthLayout.jsx` | Login and sign-up layout: photo panel on the left, form on the right |
| `components/Icon.jsx` | Small line icons (inline SVG) |
| `components/ProfessorCard.jsx` | A professor card in the list, plus the shared `Rating`, `AvailabilityBadge` and `initials` helpers |
| `components/WeeklySchedule.jsx` | Weekly slots grouped by day (with × buttons on the professor's own page) |
| `components/BookingForm.jsx` | Request form on a professor's profile: slot, upcoming date, a free 30-minute session (booked ones greyed out), then "I need help with": subject (the professor's subjects) and topic (syllabus chapters or "Other") |
| `components/AppointmentCard.jsx` | One appointment card (date, time, status, note) plus `StatusBadge` |
| `components/ReviewForm.jsx` | Review form inside a completed appointment: 1–5 star picker, subject and topic (pre-filled), optional comment |
| `components/ReviewList.jsx` | A professor's reviews, newest first, plus the `Stars` row (used on Professor detail and My profile) |
| `components/AdminProfessorRow.jsx` | One professor on the admin page: View details (profile + slots: see, add, edit, remove), Reset password, Delete |
| `components/ConfirmDialog.jsx` | Centred "Are you sure?" pop-up with a safe button (Cancel / Wait) and a red Yes button; Escape or clicking outside closes it (deleting professors, removing slots, cancelling appointments) |
| `components/AdminReports.jsx` | Admin's Reports list: refused payment-request notes not reviewed yet; Mark as reviewed moves them to Log history |
| `components/FieldError.jsx` | Short message under one form field: red error, or amber warning |
| `components/SlotPicker.jsx` | Day + start/end time wheels for one weekly slot (My profile and the admin page) |
| `components/SuccessPopup.jsx` | Centred "done" pop-up with a green tick that closes itself after 2.5 seconds (e.g. "Changes saved successfully") |
| `components/TimeWheel.jsx` | iOS-style time picker: a scrolling wheel of times in 30-minute steps (used for slot start and end times on My profile) |
| `components/Tabs.jsx` | Tab buttons with optional counts (Upcoming / Past, New / Approved / Past) |
| `components/FormError.jsx` | Red error box under forms |
| `components/MoreMenu.jsx` | Small "⋮" button that opens a menu of actions; outside click or Escape closes it (Delete on a past appointment) |
| `public/campus.jpg` | Your campus photo, used as the background (see `public/README.md`) |
| `pages/` | One file per screen: `Home`, `Login`, `Signup`, `Professors`, `ProfessorDetail`, `Chatbot`, `MyAppointments`, `Admin` (manage professors; `Login` also serves the admin login at `/admin/login`), `AdminLog` (log history at `/admin/log`), `Requests`, `MyProfile` |

Built so far: every screen. Home, Login, Sign up, Professors, Professor detail (with booking and reviews), Ask the assistant (chatbot with professor cards and Book buttons), My profile (with your reviews), My appointments (with the review form), Requests.
