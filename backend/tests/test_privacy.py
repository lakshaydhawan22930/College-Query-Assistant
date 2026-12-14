# Unit tests for removing emails and phone numbers from chat messages (rule R9). No database needed.
import pytest

from app.privacy import contains_personal_info, remove_personal_info


@pytest.mark.parametrize("message", [
    "call me on 9876543210 for Linux",
    "my number is +91 98765 43210",
    "whatsapp +91-98765-43210 please",
    "office (011) 2345 6789",
    "phone: 098765.43210",
])
def test_phone_numbers_are_removed(message):
    cleaned, removed = remove_personal_info(message)
    assert removed
    assert "[phone removed]" in cleaned
    assert sum(ch.isdigit() for ch in cleaned) < 4  # no phone digits left behind


@pytest.mark.parametrize("message", ["mail me at student@gmail.com", "ID: stu.dent+cs_1@college.ac.in, Linux help"])
def test_emails_are_removed(message):
    cleaned, removed = remove_personal_info(message)
    assert removed
    assert "@" not in cleaned
    assert "[email removed]" in cleaned


def test_email_and_phone_together_are_both_removed():
    cleaned, _ = remove_personal_info("I'm a@b.com, 9876543210, need Java help")
    assert cleaned == "I'm [email removed], [phone removed], need Java help"


@pytest.mark.parametrize("message", [
    "Who is free on Friday?",
    "free on 2026-10-28 at 14:00?",
    "slot 10:00-12:00 please",
    "CS101 exam in 2026",
    "roll no 2021CS101",
    "C++ chapter 12",
])
def test_normal_messages_are_left_alone(message):
    assert remove_personal_info(message) == (message, False)


# --- Stricter rules: short numbers, partial emails, email-provider words ---

@pytest.mark.parametrize("message", ["9882218", "992828", "98 82 21 8", "call 98-82-218", "@yahoo.com", "riya@",
                                     "name @ gmail", "mail me on gmail dot com", "my hotmail is riya"])
def test_short_numbers_and_partial_emails_count_as_contact_details(message):
    assert contains_personal_info(message)
    cleaned, removed = remove_personal_info(message)
    assert removed and "@" not in cleaned and sum(ch.isdigit() for ch in cleaned) < 6


@pytest.mark.parametrize("message", ["free on 2026-10-30 at 14:00", "on 30/10/2026", "meet @ 5pm", "12345",
                                     "Room 204, slot 10:00-12:00", "chapter 12 of the 2026 syllabus"])
def test_dates_short_numbers_and_a_lone_at_sign_are_fine(message):
    assert not contains_personal_info(message)
    assert remove_personal_info(message) == (message, False)
