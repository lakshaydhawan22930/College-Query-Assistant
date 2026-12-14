# Unit tests for the chatbot matching rules (spec section 6). No database and no Gemini needed.
from datetime import date, time

from app.matching import catalogue, match_professors, request_from_choices, score, understand
from app.schemas import ProfessorOut, SlotOut

A_MONDAY = date(2026, 10, 26)


def prof(id, name, specialization, department="Computer Science", languages=("English",), available=True,
         days=(), rating=None, reviews=0):
    slots = [SlotOut(id=id * 10 + day, day_of_week=day, start_time=time(10), end_time=time(12)) for day in days]
    return ProfessorOut(id=id, name=name, qualification="PhD", specialization=specialization, department=department,
                        languages=list(languages), is_available=available, slots=slots,
                        average_rating=rating, review_count=reviews)


PEOPLE = [
    prof(1, "Prof. Shalini Puri", "Linux", days=[1, 4], rating=4.0, reviews=1),
    prof(2, "Dr. Ashish Suri", "Java , C++", department="Information Technology", languages=["English", "Hindi"],
         days=[0], rating=4.8, reviews=5),
    prof(3, "Dr. Vikram Sethi", "HTML,Javascript,React.js", department="Information Technology", days=[4],
         rating=3.5, reviews=2),
    prof(4, "Dr. Ranjit Bains", "Vision Systems,NLP", department="Artificial Intelligence", available=False,
         days=[4], rating=5.0, reviews=3),
]


def names(result):
    return [p.name for p in result.professors]


# --- Understanding the message ---

def test_filler_words_and_single_letters_are_dropped():
    assert understand("I'm stuck, I need help with the Linux shell", A_MONDAY).keywords == ["linux", "shell"]


def test_day_names_today_and_tomorrow_are_understood():
    assert understand("Anyone on Friday?", A_MONDAY).day == 4
    assert understand("free today", A_MONDAY).day == 0
    assert understand("free tomorrow", A_MONDAY).day == 1


def test_availability_and_rating_questions_are_spotted():
    request = understand("Who is the best rated professor free now?", A_MONDAY)
    assert request.wants_available and request.wants_ratings


def test_scoring_uses_whole_words_so_java_does_not_match_javascript():
    assert score(PEOPLE[1], ["java"]) == 2
    assert score(PEOPLE[2], ["java"]) == 0


def test_name_department_and_language_add_points():
    assert score(PEOPLE[1], ["suri"]) == 3
    assert score(PEOPLE[1], ["technology"]) == 1
    assert score(PEOPLE[1], ["hindi"]) == 1


# --- Choosing professors ---

def test_subject_question_finds_the_right_professor():
    assert names(match_professors("I'm stuck on Linux permissions", PEOPLE, A_MONDAY)) == ["Prof. Shalini Puri"]


def test_language_question_finds_professors_who_speak_it():
    assert names(match_professors("someone who speaks Hindi", PEOPLE, A_MONDAY)) == ["Dr. Ashish Suri"]


def test_day_question_keeps_only_available_professors_free_that_day():
    result = match_professors("Who is free on Friday?", PEOPLE, A_MONDAY)
    assert set(names(result)) == {"Prof. Shalini Puri", "Dr. Vikram Sethi"}  # Bains has Friday but isn't available
    assert result.exact


def test_ratings_question_sorts_by_rating_and_puts_unavailable_last():
    result = match_professors("best rated professor", PEOPLE, A_MONDAY)
    assert names(result) == ["Dr. Ashish Suri", "Prof. Shalini Puri", "Dr. Vikram Sethi", "Dr. Ranjit Bains"]


def test_ratings_question_with_a_subject_stays_on_that_subject():
    assert names(match_professors("best rated Java teacher", PEOPLE, A_MONDAY)) == ["Dr. Ashish Suri"]


def test_unavailable_professor_still_shows_for_a_subject_but_ranks_last():
    many = PEOPLE + [prof(5, "Dr. New Vision", "Vision Systems")]
    assert names(match_professors("vision systems", many, A_MONDAY)) == ["Dr. New Vision", "Dr. Ranjit Bains"]


def test_no_match_falls_back_to_available_professors():
    result = match_professors("underwater basket weaving", PEOPLE, A_MONDAY)
    assert not result.exact
    assert "Dr. Ranjit Bains" not in names(result)
    assert names(result)[0] == "Dr. Ashish Suri"  # best rated first


def test_at_most_five_professors_are_returned():
    many = [prof(i, f"Prof {i}", "Linux") for i in range(1, 9)]
    assert len(match_professors("linux", many, A_MONDAY).professors) == 5


# --- Step 4b: Gemini's understanding is checked against what really exists ---

def test_request_from_choices_keeps_only_real_subjects_and_languages():
    known = catalogue(PEOPLE)
    request = request_from_choices(["linux", "Underwater"], "friday", True, False, "hindi", known, A_MONDAY)
    assert request.keywords == ["linux", "hindi"]  # "Underwater" isn't a real subject, so it's dropped
    assert request.day == 4 and request.wants_available


def test_request_from_choices_understands_tomorrow():
    assert request_from_choices([], "tomorrow", False, False, None, catalogue(PEOPLE), A_MONDAY).day == 1


def test_catalogue_lists_subjects_with_their_professors():
    subjects = catalogue(PEOPLE)["subjects"]
    assert subjects["Linux"] == ["Prof. Shalini Puri"]
    assert subjects["NLP"] == ["Dr. Ranjit Bains (not taking requests)"]
