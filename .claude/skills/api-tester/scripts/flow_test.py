# Runs the full booking flow against the LIVE API and prints a Markdown report (used by the api-tester skill).
#   python flow_test.py --professor ghei_anu --password anu123
#   python flow_test.py --cleanup apitest_1730000000      (deletes that test student and their appointments)
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta

API = "http://localhost:8000"
results = []  # (step, expected, got, ok)


def call(method, path, body=None, token=None):
    request = urllib.request.Request(API + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read() or "null")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or "null")


def check(step, expected_status, status, data):
    ok = status == expected_status
    detail = data.get("detail", "") if isinstance(data, dict) else ""
    results.append((step, expected_status, f"{status} {detail}".strip(), ok))
    return data


def next_date_on(weekday):
    days_ahead = (weekday - date.today().weekday()) % 7 or 7
    return date.today() + timedelta(days=days_ahead)


def run(professor_username, professor_password):
    status, _ = call("GET", "/health")
    if status != 200:
        sys.exit("Backend is not running on http://localhost:8000")

    student = f"apitest_{int(time.time())}"
    s = check("Sign up throwaway student", 201, *call("POST", "/api/auth/signup",
              {"username": student, "full_name": "API Test Student", "password": "apitest-pass-123"}))
    student_token = s["access_token"]
    p = check("Professor login", 200, *call("POST", "/api/auth/login",
              {"username": professor_username, "password": professor_password}))
    prof_token, prof_id = p["access_token"], p["user"]["professor_id"]

    professor = check("Professor profile", 200, *call("GET", f"/api/professors/{prof_id}", token=student_token))
    if not professor["is_available"] or not professor["slots"]:
        sys.exit("This professor is unavailable or has no slots, so the flow can't be tested.")
    slot = professor["slots"][0]

    # Use a date ~4 weeks out so it doesn't clash with real bookings
    when = next_date_on(slot["day_of_week"]) + timedelta(weeks=4)
    booking = {"professor_id": prof_id, "slot_id": slot["id"], "requested_date": when.isoformat(),
               "help_type": "exam", "subject": "API test", "topic": "Automated check", "description": "Created by api-tester"}

    a = check("Student requests appointment", 201, *call("POST", "/api/appointments", booking, student_token))
    check("Same slot + date again is refused (R5)", 409, *call("POST", "/api/appointments", booking, student_token))
    check("Wrong weekday is refused (R4)", 400, *call("POST", "/api/appointments",
          {**booking, "requested_date": (when + timedelta(days=1)).isoformat()}, student_token))
    check("Student can't approve (R2)", 403, *call("POST", f"/api/appointments/{a['id']}/approve", {}, student_token))
    check("Can't complete while pending (R6)", 409, *call("POST", f"/api/appointments/{a['id']}/complete", None, prof_token))
    check("Professor approves with note", 200, *call("POST", f"/api/appointments/{a['id']}/approve",
          {"note": "api-tester note"}, prof_token))
    check("Student can't cancel after approval", 409, *call("POST", f"/api/appointments/{a['id']}/cancel", None, student_token))
    review = {"appointment_id": a["id"], "rating": 5, "subject": "API test", "topic": "Automated check",
              "comment": "Created by api-tester"}
    check("Can't review before completed (R7)", 409, *call("POST", "/api/reviews", review, student_token))
    check("Professor marks completed", 200, *call("POST", f"/api/appointments/{a['id']}/complete", None, prof_token))

    # Phase 6: review the completed session, then check the professor's review count went up
    check("Student reviews completed session", 201, *call("POST", "/api/reviews", review, student_token))
    check("Second review is refused (R7)", 409, *call("POST", "/api/reviews", review, student_token))
    after = check("Profile after review", 200, *call("GET", f"/api/professors/{prof_id}", token=student_token))
    count_before, count_after = professor["review_count"], after["review_count"]
    results.append(("Review count went up by 1", count_before + 1, count_after, count_after == count_before + 1))

    mine = check("Student sees it in My appointments", 200, *call("GET", "/api/appointments/mine", token=student_token))
    final_status = next((x["status"] for x in mine if x["id"] == a["id"]), "missing")
    results.append(("Final status is completed", "completed", final_status, final_status == "completed"))

    b = check("Second request (to cancel)", 201, *call("POST", "/api/appointments",
              {**booking, "requested_date": (when + timedelta(weeks=1)).isoformat()}, student_token))
    check("Student cancels pending request", 200, *call("POST", f"/api/appointments/{b['id']}/cancel", None, student_token))

    passed = sum(ok for *_, ok in results)
    print(f"## API flow test, {date.today()}\n")
    print(f"Professor: `{professor_username}` · throwaway student: `{student}`\n")
    print("| # | Step | Expected | Got | Result |\n|---|---|---|---|---|")
    for i, (step, expected, got, ok) in enumerate(results, 1):
        print(f"| {i} | {step} | {expected} | {got} | {'✅' if ok else '❌'} |")
    print(f"\n**{passed}/{len(results)} passed.** Test data created: student `{student}`, "
          f"appointments {a['id']} and {b['id']}.")
    print(f"\nCLEANUP_STUDENT={student}")


def cleanup(student_username):
    sys.path.insert(0, ".")
    from app.db import SessionLocal
    from app.models import Appointment, User
    db = SessionLocal()
    user = db.query(User).filter_by(username=student_username, role="student").first()
    if user is None or not student_username.startswith("apitest_"):
        sys.exit("Only apitest_ students can be cleaned up, and this one wasn't found.")
    count = db.query(Appointment).filter_by(student_id=user.id).delete()
    db.delete(user)
    db.commit()
    print(f"Removed test student {student_username} and {count} appointment(s).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--professor")
    parser.add_argument("--password")
    parser.add_argument("--cleanup")
    args = parser.parse_args()
    if args.cleanup:
        cleanup(args.cleanup)
    else:
        run(args.professor, args.password)
