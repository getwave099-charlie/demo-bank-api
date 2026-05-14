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

    # Valid
    def test_valid_simple_email(self):
        assert validate_email("alice@example.com") is True

    def test_valid_email_with_dots(self):
        assert validate_email("first.last@example.com") is True

    def test_valid_email_with_plus(self):
        assert validate_email("alice+tag@example.com") is True

    def test_valid_email_with_numbers(self):
        assert validate_email("user123@domain456.org") is True

    def test_valid_email_with_subdomain(self):
        assert validate_email("user@mail.example.co.uk") is True

    # Invalid
    def test_invalid_email_no_at(self):
        assert validate_email("aliceexample.com") is False

    def test_invalid_email_no_domain(self):
        assert validate_email("alice@") is False

    def test_invalid_email_no_tld(self):
        assert validate_email("alice@example") is False

    def test_invalid_email_double_at(self):
        assert validate_email("alice@@example.com") is False

    def test_invalid_email_empty_string(self):
        assert validate_email("") is False

    def test_invalid_email_none(self):
        assert validate_email(None) is False

    def test_invalid_email_non_string(self):
        assert validate_email(123) is False

    def test_invalid_email_too_long(self):
        assert validate_email("a" * 250 + "@b.com") is False

    def test_invalid_email_spaces(self):
        assert validate_email("alice @example.com") is False

    def test_invalid_email_tld_single_char(self):
        assert validate_email("alice@example.c") is False


# ---------------------------------------------------------------------------
# validate_phone
# ---------------------------------------------------------------------------

class TestValidatePhone:

    # Valid
    def test_valid_phone_10_digits(self):
        assert validate_phone("1234567890") is True

    def test_valid_phone_with_plus(self):
        assert validate_phone("+1234567890") is True

    def test_valid_phone_15_digits(self):
        assert validate_phone("+123456789012345") is True

    def test_valid_phone_with_spaces(self):
        assert validate_phone("+1 234 567 890") is True

    def test_valid_phone_with_dashes(self):
        assert validate_phone("+1-234-567-890") is True

    # Invalid
    def test_invalid_phone_too_short(self):
        assert validate_phone("123") is False

    def test_invalid_phone_too_long(self):
        assert validate_phone("1234567890123456") is False

    def test_invalid_phone_letters(self):
        assert validate_phone("+1234abc890") is False

    def test_invalid_phone_empty(self):
        assert validate_phone("") is False

    def test_invalid_phone_none(self):
        assert validate_phone(None) is False

    def test_invalid_phone_non_string(self):
        assert validate_phone(1234567890) is False


# ---------------------------------------------------------------------------
# validate_amount
# ---------------------------------------------------------------------------

class TestValidateAmount:

    # Valid
    def test_valid_amount_integer(self):
        assert validate_amount(100) is True

    def test_valid_amount_decimal(self):
        assert validate_amount(Decimal("99.99")) is True

    def test_valid_amount_string(self):
        assert validate_amount("50.00") is True

    def test_valid_amount_one_decimal(self):
        assert validate_amount(Decimal("10.5")) is True

    def test_valid_amount_small(self):
        assert validate_amount(Decimal("0.01")) is True

    def test_valid_amount_large(self):
        assert validate_amount(Decimal("999999999.99")) is True

    # Invalid
    def test_invalid_amount_zero(self):
        assert validate_amount(0) is False

    def test_invalid_amount_negative(self):
        assert validate_amount(-10) is False

    def test_invalid_amount_three_decimal_places(self):
        assert validate_amount(Decimal("10.123")) is False

    def test_invalid_amount_non_numeric_string(self):
        assert validate_amount("not-a-number") is False

    def test_invalid_amount_none(self):
        assert validate_amount(None) is False

    def test_invalid_amount_empty_string(self):
        assert validate_amount("") is False


# ---------------------------------------------------------------------------
# validate_account_id
# ---------------------------------------------------------------------------

class TestValidateAccountId:

    # Valid
    def test_valid_id_10_chars(self):
        assert validate_account_id("ABCD123456") is True

    def test_valid_id_12_chars(self):
        assert validate_account_id("ABCD12345678") is True

    def test_valid_id_11_chars(self):
        assert validate_account_id("ABCD1234567") is True

    def test_valid_id_all_digits(self):
        assert validate_account_id("1234567890") is True

    def test_valid_id_all_letters(self):
        assert validate_account_id("ABCDEFGHIJ") is True

    # Invalid
    def test_invalid_id_too_short(self):
        assert validate_account_id("ABC123") is False

    def test_invalid_id_too_long(self):
        assert validate_account_id("ABCD1234567890") is False

    def test_invalid_id_special_chars(self):
        assert validate_account_id("ACC-123456") is False

    def test_invalid_id_empty(self):
        assert validate_account_id("") is False

    def test_invalid_id_none(self):
        assert validate_account_id(None) is False

    def test_invalid_id_non_string(self):
        assert validate_account_id(1234567890) is False

    def test_invalid_id_spaces(self):
        assert validate_account_id("ACC 123456") is False


# ---------------------------------------------------------------------------
# mask_account_id
# ---------------------------------------------------------------------------

class TestMaskAccountId:

    def test_mask_10_char_id(self):
        result = mask_account_id("ACC1234567")
        assert result == "ACC****567"
        assert len(result) == 10

    def test_mask_12_char_id(self):
        result = mask_account_id("ACC123456789")
        assert result == "ACC******789"
        assert len(result) == 12

    def test_mask_11_char_id(self):
        result = mask_account_id("ABCD1234567")
        assert result == "ABC*****567"
        assert len(result) == 11

    def test_mask_preserves_first_three_and_last_three(self):
        result = mask_account_id("XY1234567Z")  # 10 chars
        assert result[:3] == "XY1"
        assert result[-3:] == "67Z"

    def test_mask_invalid_id_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("short")

    def test_mask_empty_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("")

    def test_mask_non_string_raises(self):
        with pytest.raises((ValueError, TypeError)):
            mask_account_id(None)
