"""Comprehensive tests for input validation utilities."""
import pytest
from decimal import Decimal
from src.validators import (
    validate_email,
    validate_phone,
    validate_amount,
    validate_account_id,
    mask_account_id,
)


# ── Email Validation ─────────────────────────────────────────────────────────

class TestValidateEmail:
    def test_valid_email(self):
        assert validate_email("user@example.com") is True

    def test_valid_email_with_plus(self):
        assert validate_email("user+tag@example.com") is True

    def test_valid_email_with_dots(self):
        assert validate_email("first.last@example.com") is True

    def test_valid_email_with_subdomain(self):
        assert validate_email("user@mail.example.co.uk") is True

    def test_invalid_email_no_at(self):
        assert validate_email("userexample.com") is False

    def test_invalid_email_no_domain(self):
        assert validate_email("user@") is False

    def test_invalid_email_no_tld(self):
        assert validate_email("user@example") is False

    def test_invalid_email_spaces(self):
        assert validate_email("user @example.com") is False

    def test_empty_email(self):
        assert validate_email("") is False

    def test_none_email(self):
        assert validate_email(None) is False

    def test_non_string_email(self):
        assert validate_email(123) is False

    def test_email_too_long(self):
        long_local = "a" * 250
        assert validate_email(f"{long_local}@example.com") is False

    def test_invalid_email_single_char_tld(self):
        assert validate_email("user@example.c") is False


# ── Phone Validation ─────────────────────────────────────────────────────────

class TestValidatePhone:
    def test_valid_phone_with_plus(self):
        assert validate_phone("+12025551234") is True

    def test_valid_phone_without_plus(self):
        assert validate_phone("2025551234") is True

    def test_valid_phone_10_digits(self):
        assert validate_phone("1234567890") is True

    def test_valid_phone_15_digits(self):
        assert validate_phone("123456789012345") is True

    def test_valid_phone_with_spaces(self):
        assert validate_phone("+1 202 555 1234") is True

    def test_valid_phone_with_dashes(self):
        assert validate_phone("+1-202-555-1234") is True

    def test_invalid_phone_too_short(self):
        assert validate_phone("12345") is False

    def test_invalid_phone_too_long(self):
        assert validate_phone("1234567890123456") is False

    def test_invalid_phone_letters(self):
        assert validate_phone("abcdefghij") is False

    def test_empty_phone(self):
        assert validate_phone("") is False

    def test_none_phone(self):
        assert validate_phone(None) is False

    def test_non_string_phone(self):
        assert validate_phone(1234567890) is False


# ── Amount Validation ────────────────────────────────────────────────────────

class TestValidateAmount:
    def test_valid_integer_amount(self):
        assert validate_amount(100) is True

    def test_valid_decimal_amount(self):
        assert validate_amount(Decimal("99.99")) is True

    def test_valid_one_decimal_place(self):
        assert validate_amount(Decimal("10.5")) is True

    def test_valid_string_amount(self):
        assert validate_amount("50.00") is True

    def test_zero_amount(self):
        assert validate_amount(0) is False

    def test_negative_amount(self):
        assert validate_amount(-10) is False

    def test_too_many_decimal_places(self):
        assert validate_amount(Decimal("10.123")) is False

    def test_malformed_input_string(self):
        assert validate_amount("not_a_number") is False

    def test_none_amount(self):
        assert validate_amount(None) is False

    def test_very_large_amount(self):
        assert validate_amount(Decimal("999999999999.99")) is True

    def test_smallest_valid_amount(self):
        assert validate_amount(Decimal("0.01")) is True


# ── Account ID Validation ───────────────────────────────────────────────────

class TestValidateAccountId:
    def test_valid_10_char_id(self):
        assert validate_account_id("ACC1234567") is True

    def test_valid_12_char_id(self):
        assert validate_account_id("ACC123456789") is True

    def test_valid_11_char_id(self):
        assert validate_account_id("ACC12345678") is True

    def test_too_short(self):
        assert validate_account_id("ACC123456") is False

    def test_too_long(self):
        assert validate_account_id("ACC1234567890") is False

    def test_special_characters(self):
        assert validate_account_id("ACC-123456") is False

    def test_with_spaces(self):
        assert validate_account_id("ACC 123456") is False

    def test_empty_string(self):
        assert validate_account_id("") is False

    def test_none_id(self):
        assert validate_account_id(None) is False

    def test_non_string_id(self):
        assert validate_account_id(1234567890) is False

    def test_exactly_10_alphanumeric(self):
        assert validate_account_id("ABCDEFGH12") is True


# ── Account ID Masking ───────────────────────────────────────────────────────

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
        result = mask_account_id("ABCDEFGHIJK")
        assert result == "ABC*****IJK"
        assert len(result) == 11

    def test_mask_preserves_first_and_last_three(self):
        result = mask_account_id("ACC1234567")
        assert result.startswith("ACC")
        assert result.endswith("567")

    def test_mask_invalid_id_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("SHORT")

    def test_mask_empty_string_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("")

    def test_mask_none_raises(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id(None)
