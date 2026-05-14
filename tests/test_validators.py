"""Comprehensive tests for input validation utilities."""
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
    def test_valid_simple_email(self):
        assert validate_email("alice@example.com") is True

    def test_valid_email_with_dots_and_plus(self):
        assert validate_email("alice.b+tag@example.co.uk") is True

    def test_valid_email_with_percent(self):
        assert validate_email("user%name@example.com") is True

    def test_invalid_email_no_at(self):
        assert validate_email("aliceexample.com") is False

    def test_invalid_email_no_domain(self):
        assert validate_email("alice@") is False

    def test_invalid_email_no_tld(self):
        assert validate_email("alice@example") is False

    def test_invalid_email_single_char_tld(self):
        assert validate_email("alice@example.c") is False

    def test_empty_email(self):
        assert validate_email("") is False

    def test_none_email(self):
        assert validate_email(None) is False

    def test_non_string_email(self):
        assert validate_email(42) is False

    def test_email_exceeding_254_chars(self):
        long_email = "a" * 240 + "@example.com"  # 252 chars total
        assert validate_email(long_email) is True
        too_long = "a" * 243 + "@example.com"  # 255 chars
        assert validate_email(too_long) is False

    def test_email_with_spaces(self):
        assert validate_email("alice @example.com") is False


# ---------------------------------------------------------------------------
# validate_phone
# ---------------------------------------------------------------------------

class TestValidatePhone:
    def test_valid_phone_10_digits(self):
        assert validate_phone("1234567890") is True

    def test_valid_phone_with_plus(self):
        assert validate_phone("+1234567890") is True

    def test_valid_phone_15_digits(self):
        assert validate_phone("+123456789012345") is True

    def test_valid_phone_with_spaces(self):
        assert validate_phone("+1 234 567 890") is True

    def test_valid_phone_with_dashes(self):
        assert validate_phone("123-456-7890") is True

    def test_invalid_phone_too_short(self):
        assert validate_phone("12345") is False

    def test_invalid_phone_too_long(self):
        assert validate_phone("1234567890123456") is False

    def test_invalid_phone_letters(self):
        assert validate_phone("123456abcd") is False

    def test_empty_phone(self):
        assert validate_phone("") is False

    def test_none_phone(self):
        assert validate_phone(None) is False

    def test_non_string_phone(self):
        assert validate_phone(12345) is False


# ---------------------------------------------------------------------------
# validate_amount
# ---------------------------------------------------------------------------

class TestValidateAmount:
    def test_valid_positive_integer(self):
        assert validate_amount(100) is True

    def test_valid_positive_decimal(self):
        assert validate_amount(Decimal("10.50")) is True

    def test_valid_two_decimal_places(self):
        assert validate_amount(Decimal("99.99")) is True

    def test_valid_string_amount(self):
        assert validate_amount("25.50") is True

    def test_invalid_zero(self):
        assert validate_amount(0) is False

    def test_invalid_negative(self):
        assert validate_amount(Decimal("-10")) is False

    def test_invalid_three_decimal_places(self):
        assert validate_amount(Decimal("10.001")) is False

    def test_invalid_non_numeric_string(self):
        assert validate_amount("abc") is False

    def test_invalid_none(self):
        assert validate_amount(None) is False

    def test_valid_one_decimal_place(self):
        assert validate_amount(Decimal("10.5")) is True

    def test_valid_whole_number_decimal(self):
        assert validate_amount(Decimal("100")) is True

    def test_valid_very_large_amount(self):
        assert validate_amount(Decimal("999999999.99")) is True

    def test_valid_penny(self):
        assert validate_amount(Decimal("0.01")) is True


# ---------------------------------------------------------------------------
# validate_account_id
# ---------------------------------------------------------------------------

class TestValidateAccountId:
    def test_valid_10_char_id(self):
        assert validate_account_id("ACC1234567") is True

    def test_valid_12_char_id(self):
        assert validate_account_id("ACC123456789") is True

    def test_valid_11_char_id(self):
        assert validate_account_id("ACC12345678") is True

    def test_invalid_too_short(self):
        assert validate_account_id("ACC123456") is False

    def test_invalid_too_long(self):
        assert validate_account_id("ACC1234567890") is False

    def test_invalid_special_characters(self):
        assert validate_account_id("ACC-12345!") is False

    def test_empty_string(self):
        assert validate_account_id("") is False

    def test_none_value(self):
        assert validate_account_id(None) is False

    def test_non_string_value(self):
        assert validate_account_id(1234567890) is False

    def test_all_numeric(self):
        assert validate_account_id("1234567890") is True

    def test_all_alpha(self):
        assert validate_account_id("ABCDEFGHIJ") is True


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

    def test_mask_invalid_id_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("short")

    def test_mask_empty_string_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("")

    def test_mask_none_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id(None)
