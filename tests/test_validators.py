"""Comprehensive tests for src/validators.py."""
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

    def test_valid_simple_email(self):
        assert validate_email("alice@example.com") is True

    def test_valid_email_with_plus(self):
        assert validate_email("alice+tag@example.com") is True

    def test_valid_email_with_dots_in_local(self):
        assert validate_email("first.last@example.com") is True

    def test_valid_email_subdomain(self):
        assert validate_email("user@mail.example.co.uk") is True

    def test_invalid_email_missing_at(self):
        assert validate_email("aliceexample.com") is False

    def test_invalid_email_missing_domain(self):
        assert validate_email("alice@") is False

    def test_invalid_email_missing_tld(self):
        assert validate_email("alice@example") is False

    def test_invalid_email_single_char_tld(self):
        assert validate_email("alice@example.c") is False

    def test_invalid_email_spaces(self):
        assert validate_email("alice @example.com") is False

    def test_empty_string_returns_false(self):
        assert validate_email("") is False

    def test_none_returns_false(self):
        assert validate_email(None) is False

    def test_non_string_returns_false(self):
        assert validate_email(12345) is False

    def test_email_exceeding_254_chars_returns_false(self):
        long_email = "a" * 243 + "@example.com"  # 255 chars
        assert validate_email(long_email) is False

    def test_email_exactly_254_chars_is_valid(self):
        local = "a" * 241
        email = f"{local}@example.com"  # 241 + 1 + 12 = 254
        assert validate_email(email) is True


# ---------------------------------------------------------------------------
# validate_phone
# ---------------------------------------------------------------------------

class TestValidatePhone:

    def test_valid_10_digit_phone(self):
        assert validate_phone("1234567890") is True

    def test_valid_phone_with_plus(self):
        assert validate_phone("+11234567890") is True

    def test_valid_15_digit_phone(self):
        assert validate_phone("123456789012345") is True

    def test_valid_phone_with_spaces(self):
        assert validate_phone("123 456 7890") is True

    def test_valid_phone_with_dashes(self):
        assert validate_phone("123-456-7890") is True

    def test_valid_phone_with_mixed_separators(self):
        assert validate_phone("+1 234-567-8901") is True

    def test_invalid_phone_too_short(self):
        assert validate_phone("12345") is False

    def test_invalid_phone_too_long(self):
        assert validate_phone("1234567890123456") is False

    def test_invalid_phone_with_letters(self):
        assert validate_phone("12345abcde") is False

    def test_empty_string_returns_false(self):
        assert validate_phone("") is False

    def test_none_returns_false(self):
        assert validate_phone(None) is False

    def test_non_string_returns_false(self):
        assert validate_phone(12345) is False


# ---------------------------------------------------------------------------
# validate_amount
# ---------------------------------------------------------------------------

class TestValidateAmount:

    def test_valid_integer_amount(self):
        assert validate_amount(100) is True

    def test_valid_decimal_one_place(self):
        assert validate_amount("99.9") is True

    def test_valid_decimal_two_places(self):
        assert validate_amount("49.99") is True

    def test_zero_returns_false(self):
        assert validate_amount(0) is False

    def test_negative_returns_false(self):
        assert validate_amount(-10) is False

    def test_three_decimal_places_returns_false(self):
        assert validate_amount("10.001") is False

    def test_non_numeric_string_returns_false(self):
        assert validate_amount("abc") is False

    def test_large_amount_is_valid(self):
        assert validate_amount("99999999.99") is True

    def test_very_small_positive_amount(self):
        assert validate_amount("0.01") is True

    def test_float_input_is_valid(self):
        assert validate_amount(10.50) is True


# ---------------------------------------------------------------------------
# validate_account_id
# ---------------------------------------------------------------------------

class TestValidateAccountId:

    def test_valid_10_char_id(self):
        assert validate_account_id("ABCD123456") is True

    def test_valid_12_char_id(self):
        assert validate_account_id("ABCDEF123456") is True

    def test_valid_11_char_id(self):
        assert validate_account_id("ACC12345678") is True

    def test_too_short_returns_false(self):
        assert validate_account_id("ACC12345") is False

    def test_too_long_returns_false(self):
        assert validate_account_id("ACC1234567890") is False

    def test_special_chars_returns_false(self):
        assert validate_account_id("ACC-123456") is False

    def test_empty_string_returns_false(self):
        assert validate_account_id("") is False

    def test_none_returns_false(self):
        assert validate_account_id(None) is False

    def test_non_string_returns_false(self):
        assert validate_account_id(1234567890) is False


# ---------------------------------------------------------------------------
# mask_account_id
# ---------------------------------------------------------------------------

class TestMaskAccountId:

    def test_mask_10_char_id(self):
        masked = mask_account_id("ACC1234567")
        assert masked == "ACC****567"

    def test_mask_12_char_id(self):
        masked = mask_account_id("ABCDEF123456")
        assert masked == "ABC******456"

    def test_mask_preserves_first_three_and_last_three(self):
        masked = mask_account_id("XYZ98765432")
        assert masked.startswith("XYZ")
        assert masked.endswith("432")
        assert "*" in masked

    def test_mask_invalid_id_raises_value_error(self):
        with pytest.raises(ValueError):
            mask_account_id("short")

    def test_mask_empty_id_raises_value_error(self):
        with pytest.raises(ValueError):
            mask_account_id("")
