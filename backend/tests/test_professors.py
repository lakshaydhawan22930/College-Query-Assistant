# Integration tests for browsing professors (F4, F5) and professors editing their profile and slots (F6, F7).
import pytest

from conftest import auth_header

DEPT = "Test Dept QZ"  # unusual name so filters only match the professors made in these tests


@pytest.fixture
def setup(client, make_professor, make_student):
    """Three test professors + one student, and a logged-in header for each role."""
    ada = make_professor("t_ada", name="Ada Test", department=DEPT, languages=["English", "Hindi"],
                         specialization="Recursion and Algorithms", slots=[(2, "14:00", "15:00"), (0, "10:00", "11:00")])
    bob = make_professor("t_bob", name="Bob Test", department=DEPT, languages=["Tamil"],
                         specialization="Databases", is_available=False)
    make_professor("t_cy", name="Cy Test", department="Other Test Dept", languages=["English"])
    make_student("t_stu")
    return {
        "ada": ada, "bob": bob,
        "student": auth_header(client, "t_stu"),
        "ada_login": auth_header(client, "t_ada"),
    }


def names(response):
    return [p["name"] for p in response.json()]


# --- F4: list and filters ---

def test_listing_professors_needs_login(client):
    assert client.get("/api/professors").status_code == 401


def test_filter_by_department(client, setup):
    response = client.get("/api/professors", params={"department": DEPT}, headers=setup["student"])
    assert response.status_code == 200
    assert names(response) == ["Ada Test", "Bob Test"]  # available professors first


def test_filter_by_language(client, setup):
    response = client.get("/api/professors", params={"department": DEPT, "language": "Hindi"}, headers=setup["student"])
    assert names(response) == ["Ada Test"]


def test_filter_available_only(client, setup):
    response = client.get("/api/professors", params={"department": DEPT, "available": "true"}, headers=setup["student"])
    assert names(response) == ["Ada Test"]


def test_search_matches_specialization_ignoring_case(client, setup):
    response = client.get("/api/professors", params={"q": "RECURSION and alg"}, headers=setup["student"])
    assert "Ada Test" in names(response)
    assert "Bob Test" not in names(response)


# --- F5: detail ---

def test_detail_shows_slots_in_week_order(client, setup):
    response = client.get(f"/api/professors/{setup['ada'].id}", headers=setup["student"])
    assert response.status_code == 200
    body = response.json()
    assert [s["day_of_week"] for s in body["slots"]] == [0, 2]  # Monday before Wednesday
    assert body["average_rating"] is None and body["review_count"] == 0


def test_detail_of_missing_professor_is_404(client, setup):
    assert client.get("/api/professors/999999", headers=setup["student"]).status_code == 404


# --- F6: edit own profile ---

def test_professor_updates_own_profile(client, setup):
    response = client.put("/api/professors/me", headers=setup["ada_login"],
                          json={"specialization": "Graphs", "languages": [" Punjabi", "punjabi", "English"],
                                "is_available": False})
    assert response.status_code == 200
    body = response.json()
    assert body["specialization"] == "Graphs"
    assert body["languages"] == ["Punjabi", "English"]  # trimmed, duplicates removed
    assert body["is_available"] is False
    assert body["department"] == DEPT  # fields not sent stay the same


def test_empty_language_list_is_rejected(client, setup):
    response = client.put("/api/professors/me", headers=setup["ada_login"], json={"languages": ["  "]})
    assert response.status_code == 400


def test_student_cannot_edit_a_profile(client, setup):
    response = client.put("/api/professors/me", headers=setup["student"], json={"specialization": "Hacked"})
    assert response.status_code == 403


# --- F7: schedule slots ---

def test_professor_adds_a_slot(client, setup):
    response = client.post("/api/professors/me/slots", headers=setup["ada_login"],
                           json={"day_of_week": 4, "start_time": "09:00", "end_time": "10:00"})
    assert response.status_code == 201
    assert response.json()["day_of_week"] == 4


def test_slot_ending_before_it_starts_is_400(client, setup):
    response = client.post("/api/professors/me/slots", headers=setup["ada_login"],
                           json={"day_of_week": 4, "start_time": "11:00", "end_time": "10:00"})
    assert response.status_code == 400
    assert response.json()["detail"] == "End time must be after start time"


def test_overlapping_slot_is_409(client, setup):
    response = client.post("/api/professors/me/slots", headers=setup["ada_login"],
                           json={"day_of_week": 0, "start_time": "10:30", "end_time": "11:30"})
    assert response.status_code == 409


def test_professor_removes_own_slot(client, setup):
    slot_id = setup["ada"].slots[0].id
    assert client.delete(f"/api/professors/me/slots/{slot_id}", headers=setup["ada_login"]).status_code == 204


def test_cannot_remove_another_professors_slot(client, setup, make_professor):
    other = make_professor("t_other", slots=[(1, "09:00", "10:00")])
    response = client.delete(f"/api/professors/me/slots/{other.slots[0].id}", headers=setup["ada_login"])
    assert response.status_code == 404


def test_student_cannot_add_slots(client, setup):
    response = client.post("/api/professors/me/slots", headers=setup["student"],
                           json={"day_of_week": 1, "start_time": "09:00", "end_time": "10:00"})
    assert response.status_code == 403


def test_changing_name_updates_profile_and_login_account(client, setup, db):
    response = client.put("/api/professors/me", headers=setup["ada_login"], json={"name": "Dr. Ada Renamed"})
    assert response.json()["name"] == "Dr. Ada Renamed"
    db.refresh(setup["ada"].user)
    assert setup["ada"].user.full_name == "Dr. Ada Renamed"  # users table kept in sync
    me = client.get("/api/auth/me", headers=setup["ada_login"]).json()
    assert me["full_name"] == "Dr. Ada Renamed"
