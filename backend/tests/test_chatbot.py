# Tests for /api/chat (F14, F15) and gemini.py. Gemini is always faked here, so tests never use the real API or quota.
from datetime import time

import pytest

from app import config, gemini
from app.routers.chatbot import GREETING_REPLY, MATCH_REPLY, NO_MATCH_REPLY, PAYMENT_REPLY
from app.schemas import ProfessorOut, SlotOut
from conftest import auth_header


@pytest.fixture
def logins(client, make_professor, make_student):
    make_professor("t_prof_chat", name="Prof Quantum", specialization="Quantumbasketry", slots=[(4, "10:00", "11:00")])
    make_student("t_stu_chat")
    return {"student": auth_header(client, "t_stu_chat"), "professor": auth_header(client, "t_prof_chat")}


def ask(client, headers, message):
    return client.post("/api/chat", headers=headers, json={"message": message})


# --- /api/chat ---

def test_ai_reply_is_returned_with_the_matching_cards(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: "Try Prof Quantum!")
    body = ask(client, logins["student"], "help with quantumbasketry").json()
    assert body["used_ai"] is True
    assert body["reply"] == "Try Prof Quantum!"
    assert body["professors"][0]["name"] == "Prof Quantum"


def test_f15_fallback_when_gemini_fails_still_shows_the_cards(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: None)
    body = ask(client, logins["student"], "help with quantumbasketry").json()
    assert body["used_ai"] is False
    assert body["reply"] == MATCH_REPLY
    assert body["professors"][0]["name"] == "Prof Quantum"


def test_no_match_gives_the_couldnt_find_message(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: None)
    body = ask(client, logins["student"], "zzzunknowntopiczzz").json()
    assert body["reply"] == NO_MATCH_REPLY
    assert all(p["is_available"] for p in body["professors"])


def test_r9_email_and_phone_never_reach_gemini(client, logins, monkeypatch):
    sent_to_gemini = []
    monkeypatch.setattr(gemini, "write_reply",
                        lambda message, professors, exact: sent_to_gemini.append(message) or "Try Prof Quantum!")
    body = ask(client, logins["student"], "I'm stu@gmail.com, call 9876543210, help with quantumbasketry").json()
    assert sent_to_gemini == ["I'm [email removed], call [phone removed], help with quantumbasketry"]
    assert body["removed_personal_info"] is True
    assert body["professors"][0]["name"] == "Prof Quantum"  # matching still works on the cleaned message
    assert "stu@gmail.com" not in str(body) and "9876543210" not in str(body)


def test_normal_message_is_not_flagged(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: None)
    assert ask(client, logins["student"], "quantumbasketry on 2026-10-28").json()["removed_personal_info"] is False


# --- Messages that aren't study questions (spec section 6, step 0b and OFF_TOPIC) ---

def gemini_must_not_be_called(monkeypatch):
    def fail(*args):
        raise AssertionError("Gemini was called")
    monkeypatch.setattr(gemini, "write_reply", fail)


@pytest.mark.parametrize("message", ["i will charge 20 dollars", "pay 500rs via UPI", "what are the fees?"])
def test_money_talk_gets_the_free_sessions_reply_without_gemini(client, logins, monkeypatch, message):
    gemini_must_not_be_called(monkeypatch)
    body = ask(client, logins["student"], message).json()
    assert body["off_topic"] is True
    assert body["professors"] == []
    assert body["reply"] == PAYMENT_REPLY


@pytest.mark.parametrize("message", ["Hello", "hi there!", "thanks", "Good morning, how are you?"])
def test_a_greeting_gets_guidance_without_gemini(client, logins, monkeypatch, message):
    gemini_must_not_be_called(monkeypatch)
    body = ask(client, logins["student"], message).json()
    assert (body["off_topic"], body["professors"], body["reply"]) == (True, [], GREETING_REPLY)


def test_gemini_marks_an_off_topic_question_and_the_cards_are_hidden(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact:
                        "OFF_TOPIC: I can only help you find a professor. Try: who teaches SQL?")
    body = ask(client, logins["student"], "what's the weather today").json()
    assert body["off_topic"] is True and body["professors"] == []
    assert body["reply"] == "I can only help you find a professor. Try: who teaches SQL?"  # marker removed
    assert body["used_ai"] is True


def test_a_study_question_is_not_off_topic(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: "Try Prof Quantum!")
    body = ask(client, logins["student"], "help with quantumbasketry").json()
    assert body["off_topic"] is False and body["professors"]


def test_professor_cannot_use_the_chatbot(client, logins):
    assert ask(client, logins["professor"], "linux").status_code == 403


def test_chatbot_needs_a_login(client, logins):
    assert client.post("/api/chat", json={"message": "linux"}).status_code == 401


@pytest.mark.parametrize("message", ["", "   ", "x" * 501])
def test_empty_or_too_long_message_is_400(client, logins, message):
    assert ask(client, logins["student"], message).status_code == 400


# --- gemini.py ---

PROFESSORS = [ProfessorOut(id=1, name="Prof. Shalini Puri", qualification="PhD", specialization="Linux",
                           department="Computer Science", languages=["English"], is_available=True,
                           slots=[SlotOut(id=1, day_of_week=4, start_time=time(14), end_time=time(16))],
                           average_rating=4.5, review_count=2)]


class FakeModels:
    def __init__(self, reply=None, error=None):
        self.reply, self.error, self.prompt = reply, error, None

    def generate_content(self, model, contents, config):
        self.prompt = contents
        if self.error:
            raise self.error
        return type("Response", (), {"text": self.reply})()


def fake_gemini(monkeypatch, **behaviour):
    models = FakeModels(**behaviour)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(gemini.genai, "Client", lambda **kwargs: type("Client", (), {"models": models})())
    return models


def test_no_key_means_no_ai_reply(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    assert gemini.write_reply("linux", PROFESSORS, exact=True) is None


def test_any_gemini_error_means_no_ai_reply(monkeypatch):
    fake_gemini(monkeypatch, error=RuntimeError("429 quota used up"))
    assert gemini.write_reply("linux", PROFESSORS, exact=True) is None


def test_empty_gemini_reply_means_no_ai_reply(monkeypatch):
    fake_gemini(monkeypatch, reply="   ")
    assert gemini.write_reply("linux", PROFESSORS, exact=True) is None


def test_gemini_gets_only_the_chosen_professors_with_rating_and_slots(monkeypatch):
    models = fake_gemini(monkeypatch, reply="Prof. Puri can help!")
    assert gemini.write_reply("Linux on Friday?", PROFESSORS, exact=True) == "Prof. Puri can help!"
    assert "Linux on Friday?" in models.prompt
    assert "Prof. Shalini Puri" in models.prompt
    assert "rated 4.5/5 from 2 review(s)" in models.prompt
    assert "Friday 14:00-16:00" in models.prompt


# --- Step 4b: Gemini helps understand questions the rules can't ---

def understanding(**fields):
    return gemini.Understanding(**{"kind": "find_professor", **fields})


def test_rules_understood_it_so_gemini_is_not_asked_to_understand(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "understand_question", lambda *args: pytest.fail("understand_question was called"))
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: "Try Prof Quantum!")
    assert ask(client, logins["student"], "help with quantumbasketry").json()["professors"][0]["name"] == "Prof Quantum"


def test_gemini_maps_other_words_to_a_real_subject(client, logins, monkeypatch):
    # "woven quanta" means nothing to the rules; Gemini says it's about Quantumbasketry
    monkeypatch.setattr(gemini, "understand_question", lambda message, subjects, languages:
                        understanding(subjects=["quantumbasketry"]) if "Quantumbasketry" in subjects else None)
    seen = {}
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: seen.update(exact=exact) or "Done")
    body = ask(client, logins["student"], "I'm stuck on woven quanta").json()
    assert body["professors"][0]["name"] == "Prof Quantum"
    assert seen["exact"] is True and body["off_topic"] is False


def test_subjects_gemini_makes_up_are_dropped(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "understand_question", lambda *args: understanding(subjects=["Underwater Weaving"]))
    seen = {}
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: seen.update(exact=exact) or None)
    body = ask(client, logins["student"], "help me with underwater weaving").json()
    assert seen["exact"] is False  # nothing real matched, so the usual "couldn't find an exact match" list
    assert body["reply"] == NO_MATCH_REPLY


def test_list_of_subjects_comes_from_the_database_and_gemini_frames_it(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "understand_question", lambda *args: understanding(kind="list_subjects"))
    seen = {}
    monkeypatch.setattr(gemini, "write_list_reply", lambda message, heading, lines:
                        seen.update(heading=heading, lines=lines) or "Here are the subjects!")
    body = ask(client, logins["student"], "i just wanted list of subjects").json()
    assert body["reply"] == "Here are the subjects!" and body["used_ai"] is True
    assert body["professors"] == [] and body["off_topic"] is False
    assert seen["heading"] == "Subjects you can get help with"
    assert "Quantumbasketry: Prof Quantum" in seen["lines"]


def test_list_of_subjects_without_gemini_writing_shows_the_plain_list(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "understand_question", lambda *args: understanding(kind="list_subjects"))
    monkeypatch.setattr(gemini, "write_list_reply", lambda *args: None)
    body = ask(client, logins["student"], "i just wanted list of subjects").json()
    assert body["reply"].startswith("Subjects you can get help with:") and "Quantumbasketry" in body["reply"]
    assert body["used_ai"] is False


def test_off_topic_understanding_uses_one_request_only(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "understand_question", lambda *args:
                        understanding(kind="off_topic", reply="I can help you find professors."))
    monkeypatch.setattr(gemini, "write_reply", lambda *args: pytest.fail("a second request was made"))
    body = ask(client, logins["student"], "write me a poem about the moon").json()
    assert (body["reply"], body["off_topic"], body["professors"]) == ("I can help you find professors.", True, [])


def test_if_understanding_fails_the_rules_carry_on(client, logins, monkeypatch):
    monkeypatch.setattr(gemini, "understand_question", lambda *args: None)
    monkeypatch.setattr(gemini, "write_reply", lambda message, professors, exact: None)
    assert ask(client, logins["student"], "zzzunknowntopiczzz").json()["reply"] == NO_MATCH_REPLY


def test_understand_question_reads_gemini_json(monkeypatch):
    fake_gemini(monkeypatch, reply='{"kind": "find_professor", "subjects": ["Linux"], "day": "Friday"}')
    wants = gemini.understand_question("chmod on friday?", ["Linux", "SQL"], ["English"])
    assert (wants.kind, wants.subjects, wants.day) == ("find_professor", ["Linux"], "Friday")


def test_understand_question_with_bad_json_returns_nothing(monkeypatch):
    fake_gemini(monkeypatch, reply="not json at all")
    assert gemini.understand_question("chmod?", ["Linux"], ["English"]) is None
