# Unit tests: passwords are hashed (rule R8) and can be checked against the hash.
from app.passwords import hash_password, verify_password


def test_hash_is_not_the_plain_password():
    assert hash_password("secret123") != "secret123"


def test_correct_password_matches_and_wrong_one_does_not():
    stored_hash = hash_password("secret123")
    assert verify_password("secret123", stored_hash)
    assert not verify_password("wrong-password", stored_hash)


def test_same_password_gives_different_hashes():
    # bcrypt adds random "salt", so two users with the same password get different hashes
    assert hash_password("secret123") != hash_password("secret123")
