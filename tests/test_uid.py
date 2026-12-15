import pytest
from swiss_uid_register import format_uid, is_valid_uid, parse_uid


def test_valid_known_uids():
    assert is_valid_uid("CHE-116.281.710")  # Nestle SA, published
    assert is_valid_uid("CHE116281710")
    assert is_valid_uid("che-116.281.710 MWST")


def test_invalid_check_digit_and_shape():
    assert not is_valid_uid("CHE-116.281.711")
    assert not is_valid_uid("116281710")
    assert not is_valid_uid("")


def test_format_and_parse():
    assert format_uid("CHE116281710") == "CHE-116.281.710"
    assert parse_uid("CHE-116.281.710") == "116281710"
    with pytest.raises(ValueError):
        parse_uid("abc")
