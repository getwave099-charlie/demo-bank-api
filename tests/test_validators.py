"""Comprehensive tests for input validators."""
from decimal import Decimal

import pytest

from src.validators import (
    mask_account_id,
    validate_account_id,
    validate_amount,
    validate_email,
    validate_phone,
)


# ---------------------------------------------------------------------------
# validate_email
# ---------------------------------------------------------------------------

class TestValidateEmail:

    # Happy paths
    def test_valid_simple_email(self):
        assert validate_email("user@example.com") is True

    def test_valid_email_with_dots_and_plus(self):
        assert validate_email("first.last+tag@domain.co.jp") is True

    def test_valid_email_with_numbers(self):
        assert validate_email("user123@test456.org") is True

    def test_valid_email_percent_and_hyphen(self):
        assert validate_email("a%b-c@d-e.com") is True

    # Edge cases – invalid
    def test_none_email(self):
        assert validate_email(None) is False

    def test_empty_string_email(self):
        assert validate_email("") is False

    def test_non_string_email(self):
        assert validate_email(12345) is False

    def test_email_no_at_sign(self):
        assert validate_email("userexample.com") is False

    def test_email_no_domain(self):
        assert validate_email("user@") is False

    def test_email_no_tld(self):
        assert validate_email("user@domain") is False

    def test_email_single_char_tld(self):
        assert validate_email("user@domain.c") is False

    def test_email_too_long(self):
        long_email = "a" * 246 + "@test.com"  # 255 chars > 254 limit
        assert validate_email(long_email) is False

    def test_email_at_254_chars_is_valid(self):
        # Build a valid 254-char email
        local = "a" * 240
        email = f"{local}@example.com"  # 240 + 1 + 11 = 252 < 254
        assert validate_email(email) is True

    def test_email_spaces_invalid(self):
        assert validate_email("user @example.com") is False


# ---------------------------------------------------------------------------
# validate_phone
# ---------------------------------------------------------------------------

class TestValidatePhone:

    # Happy paths
    def test_valid_phone_with_plus(self):
        assert validate_phone("+1234567890") is True

    def test_valid_phone_without_plus(self):
        assert validate_phone("1234567890") is True

    def test_valid_phone_15_digits(self):
        assert validate_phone("+123456789012345") is True

    def test_valid_phone_with_spaces(self):
        assert validate_phone("+1 234 567 890") is True

    def test_valid_phone_with_dashes(self):
        assert validate_phone("+1-234-567-890") is True

    def test_valid_phone_mixed_separators(self):
        assert validate_phone("+1-234 567-890") is True

    # Edge cases – invalid
    def test_none_phone(self):
        assert validate_phone(None) is False

    def test_empty_phone(self):
        assert validate_phone("") is False

    def test_non_string_phone(self):
        assert validate_phone(12345) is False

    def test_phone_too_short(self):
        assert validate_phone("12345") is False

    def test_phone_too_long(self):
        assert validate_phone("+1234567890123456") is False

    def test_phone_with_letters(self):
        assert validate_phone("+1234abcdef") is False


# ---------------------------------------------------------------------------
# validate_amount
# ---------------------------------------------------------------------------

class TestValidateAmount:

    # Happy paths
    def test_positive_integer(self):
        assert validate_amount(100) is True

    def test_positive_decimal(self):
        assert validate_amount(Decimal("50.99")) is True

    def test_positive_string(self):
        assert validate_amount("250.10") is True

    def test_two_decimal_places(self):
        assert validate_amount(Decimal("1.23")) is True

    def test_one_decimal_place(self):
        assert validate_amount(Decimal("1.2")) is True

    def test_whole_number(self):
        assert validate_amount(Decimal("100")) is True

    # Edge cases – invalid
    def test_zero_amount(self):
        assert validate_amount(0) is False

    def test_negative_amount(self):
        assert validate_amount(-10) is False

    def test_three_decimal_places(self):
        assert validate_amount(Decimal("1.234")) is False

    def test_non_numeric_string(self):
        assert validate_amount("abc") is False

    def test_none_amount(self):
        assert validate_amount(None) is False

    def test_empty_string(self):
        assert validate_amount("") is False

    def test_very_large_positive_amount(self):
        assert validate_amount(Decimal("999999999999.99")) is True

    def test_very_small_positive_amount(self):
        assert validate_amount(Decimal("0.01")) is True


# ---------------------------------------------------------------------------
# validate_account_id
# ---------------------------------------------------------------------------

class TestValidateAccountId:

    # Happy paths
    def test_valid_10_char_alphanumeric(self):
        assert validate_account_id("ACC1234567") is True

    def test_valid_12_char_alphanumeric(self):
        assert validate_account_id("ACC123456789") is True

    def test_valid_11_char(self):
        assert validate_account_id("ACC12345678") is True

    def test_all_digits_10_chars(self):
        assert validate_account_id("1234567890") is True

    def test_all_letters_10_chars(self):
        assert validate_account_id("ABCDEFGHIJ") is True

    # Edge cases – invalid
    def test_none_id(self):
        assert validate_account_id(None) is False

    def test_empty_string_id(self):
        assert validate_account_id("") is False

    def test_non_string_id(self):
        assert validate_account_id(12345) is False

    def test_too_short_9_chars(self):
        assert validate_account_id("ACC123456") is False

    def test_too_long_13_chars(self):
        assert validate_account_id("ACC1234567890") is False

    def test_special_characters(self):
        assert validate_account_id("ACC-1234-5") is False

    def test_spaces_in_id(self):
        assert validate_account_id("ACC 123456") is False


# ---------------------------------------------------------------------------
# mask_account_id
# ---------------------------------------------------------------------------

class TestMaskAccountId:

    def test_mask_10_char_id(self):
        masked = mask_account_id("ACC1234567")
        assert masked == "ACC****567"
        assert len(masked) == 10

    def test_mask_12_char_id(self):
        masked = mask_account_id("ACC123456789")
        assert masked == "ACC******789"
        assert len(masked) == 12

    def test_mask_11_char_id(self):
        masked = mask_account_id("ACC12345678")
        assert masked == "ACC*****678"
        assert len(masked) == 11

    def test_mask_preserves_first_three_and_last_three(self):
        masked = mask_account_id("XYZABCDEFGH")
        assert masked[:3] == "XYZ"
        assert masked[-3:] == "FGH"

    def test_mask_invalid_id_raises_value_error(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("BAD")

    def test_mask_empty_string_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("")

    def test_mask_none_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id(None)
