"""Comprehensive tests for input validation utilities."""
from decimal import Decimal

import pytest

from src.validators import (
    validate_email,
    validate_phone,
    validate_amount,
    validate_account_id,
    mask_account_id,
)


# ---------------------------------------------------------------------------
# validate_email
# ---------------------------------------------------------------------------

class TestValidateEmail:

    # Happy path
    def test_valid_simple_email(self):
        assert validate_email("alice@example.com") is True

    def test_valid_email_with_dots(self):
        assert validate_email("first.last@example.com") is True

    def test_valid_email_with_plus(self):
        assert validate_email("user+tag@example.com") is True

    def test_valid_email_with_subdomain(self):
        assert validate_email("user@mail.example.co.uk") is True

    # Edge cases / invalid
    def test_empty_string_returns_false(self):
        assert validate_email("") is False

    def test_none_returns_false(self):
        assert validate_email(None) is False

    def test_non_string_returns_false(self):
        assert validate_email(42) is False

    def test_missing_at_sign(self):
        assert validate_email("aliceexample.com") is False

    def test_missing_domain(self):
        assert validate_email("alice@") is False

    def test_missing_tld(self):
        assert validate_email("alice@example") is False

    def test_double_at(self):
        assert validate_email("alice@@example.com") is False

    def test_email_exceeds_254_chars(self):
        long_email = "a" * 245 + "@test.com"  # 254 chars exactly
        assert validate_email(long_email) is True
        too_long = "a" * 246 + "@test.com"  # 255 chars
        assert validate_email(too_long) is False


# ---------------------------------------------------------------------------
# validate_phone
# ---------------------------------------------------------------------------

class TestValidatePhone:

    # Happy path
    def test_valid_phone_with_plus(self):
        assert validate_phone("+1234567890") is True

    def test_valid_phone_15_digits(self):
        assert validate_phone("+123456789012345") is True

    def test_valid_phone_10_digits(self):
        assert validate_phone("1234567890") is True

    def test_valid_phone_with_spaces(self):
        assert validate_phone("+1 234 567 8901") is True

    def test_valid_phone_with_dashes(self):
        assert validate_phone("123-456-7890") is True

    # Edge cases / invalid
    def test_empty_string_returns_false(self):
        assert validate_phone("") is False

    def test_none_returns_false(self):
        assert validate_phone(None) is False

    def test_non_string_returns_false(self):
        assert validate_phone(12345) is False

    def test_too_short(self):
        assert validate_phone("12345") is False

    def test_too_long(self):
        assert validate_phone("1234567890123456") is False

    def test_alphabetic_chars_invalid(self):
        assert validate_phone("+1234abcdef") is False


# ---------------------------------------------------------------------------
# validate_amount
# ---------------------------------------------------------------------------

class TestValidateAmount:

    # Happy path
    def test_valid_integer_amount(self):
        assert validate_amount(100) is True

    def test_valid_decimal_amount(self):
        assert validate_amount(Decimal("99.99")) is True

    def test_valid_string_amount(self):
        assert validate_amount("50.25") is True

    def test_valid_one_decimal_place(self):
        assert validate_amount(Decimal("10.5")) is True

    # Edge cases
    def test_zero_returns_false(self):
        assert validate_amount(0) is False

    def test_negative_returns_false(self):
        assert validate_amount(-10) is False

    def test_three_decimal_places_returns_false(self):
        assert validate_amount(Decimal("10.123")) is False

    def test_non_numeric_string_returns_false(self):
        assert validate_amount("abc") is False

    def test_none_returns_false(self):
        assert validate_amount(None) is False

    def test_very_large_amount_valid(self):
        assert validate_amount(Decimal("99999999999.99")) is True

    def test_smallest_valid_amount(self):
        assert validate_amount(Decimal("0.01")) is True


# ---------------------------------------------------------------------------
# validate_account_id
# ---------------------------------------------------------------------------

class TestValidateAccountId:

    # Happy path
    def test_valid_10_char_id(self):
        assert validate_account_id("ACC1234567") is True

    def test_valid_12_char_id(self):
        assert validate_account_id("ACC123456789") is True

    def test_valid_11_char_id(self):
        assert validate_account_id("ACC12345678") is True

    # Edge cases / invalid
    def test_too_short(self):
        assert validate_account_id("ACC12345") is False

    def test_too_long(self):
        assert validate_account_id("ACC1234567890") is False

    def test_special_characters_invalid(self):
        assert validate_account_id("ACC-123456") is False

    def test_empty_string_returns_false(self):
        assert validate_account_id("") is False

    def test_none_returns_false(self):
        assert validate_account_id(None) is False

    def test_non_string_returns_false(self):
        assert validate_account_id(12345678901) is False


# ---------------------------------------------------------------------------
# mask_account_id
# ---------------------------------------------------------------------------

class TestMaskAccountId:

    def test_mask_10_char_id(self):
        # ACC1234567 → ACC****567
        assert mask_account_id("ACC1234567") == "ACC****567"

    def test_mask_12_char_id(self):
        # ACC123456789 → ACC******789
        assert mask_account_id("ACC123456789") == "ACC******789"

    def test_mask_11_char_id(self):
        # ACC12345678 → ACC*****678
        assert mask_account_id("ACC12345678") == "ACC*****678"

    def test_mask_invalid_id_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("short")

    def test_mask_empty_string_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("")

    def test_mask_preserves_first_three_and_last_three(self):
        masked = mask_account_id("ABCDEFGHIJ")
        assert masked[:3] == "ABC"
        assert masked[-3:] == "HIJ"
        assert "*" in masked
