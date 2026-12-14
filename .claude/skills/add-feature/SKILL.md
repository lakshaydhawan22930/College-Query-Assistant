---
name: add-feature
description: Adds a new feature to the College Query Assistant the project's way — FastAPI router + Pydantic schemas + React page + api.js calls + route + tests + README updates — after checking it is described in docs/spec.md. Use when the user asks to add a feature, endpoint, API route, page or screen.
---

# Add Feature

Every feature is built in the same shape, so the codebase stays predictable for a beginner. Work from the project root.

## Step 0: Spec first
1. Find the feature in `docs/spec.md` (its F-number, its API rows in section 7, its screen in section 8, and the rules R1–R9 that apply).
2. If the feature is **not** in the spec, write the proposed spec change and **ask the user to approve it**. Add it to `spec.md` before writing any code.

## Step 1: Backend
| File | What to add |
|---|---|
| `backend/app/schemas.py` | Pydantic models for the request and response bodies (`XCreate`, `XOut`, …), with limits from the spec (lengths, 1–5 ranges) |
| `backend/app/routers/<area>.py` | A new file (or an existing one for the same area). Start it with a purpose comment, then `router = APIRouter(prefix="/api/<area>", tags=["<area>"])` |
| `backend/app/main.py` | `app.include_router(<area>.router)` if the router is new |

Router function pattern:
```python
@router.post("/{item_id}/approve", response_model=AppointmentOut)
def approve_appointment(item_id: int, body: DecisionIn,
                        db: Session = Depends(get_db),
                        professor: User = Depends(require_role("professor"))):
    """F10: professor approves a pending request (rules R2, R6)."""
    appointment = get_or_404(db, Appointment, item_id)
    ...
```
- Put the F/R numbers in the docstring.
- Use the error codes from spec section 7: 400 bad input, 401 not logged in, 403 wrong role or not yours, 404 not found, 409 conflict.
- Never log or return passwords, tokens or keys. Don't add email or phone fields (rule R9).

## Step 2: Frontend
| File | What to add |
|---|---|
| `frontend/src/api.js` | One small function per endpoint, e.g. `export function approveAppointment(id, note) { return apiRequest(\`/api/appointments/${id}/approve\`, { method: "POST", body: { note } }); }` |
| `frontend/src/pages/<Name>.jsx` | The page: purpose comment, `useState` for data/loading/error, call `api.js` (never `fetch` directly), show the error message if one comes back |
| `frontend/src/App.jsx` | `<Route path="..." element={<Name />} />` |
| `frontend/src/components/TopBar.jsx` | A link, only if the page needs one, shown for the right role |

## Step 3: Tests
Add `backend/tests/test_<area>.py` with at least: one success case, one case that should be refused for each rule involved (check the exact status code), and one wrong-role case. Run `.\venv\Scripts\python.exe -m pytest -q` in `backend/` and make sure it passes. (If the `write-tests` skill exists, follow it.)

## Step 4: Docs
- Add the new files to the `README.md` of each folder you touched (one line per file: what it does).
- Tick the matching box in `docs/plan.md`.
- Finish with the `review-changes` skill.

## Style rules
- Every new `.py`/`.jsx`/`.js` file starts with a one-line comment saying what it's for.
- Small functions, clear names, no clever tricks. This is a beginner's project.
