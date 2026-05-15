"""Comprehensive tests for input validators."""
from decimal import Decimal
import pytest
from src.validators import (
    validate_email,
    validate_phone,
    validate_amount,
    validate_account_id,
    mask_account_id,
)


# ─── Email Validation ──────────────────────────────────────────────────────────

class TestValidateEmail:
    """Verify email format validation."""

    def test_valid_email(self):
        assert validate_email("alice@example.com") is True

    def test_valid_email_with_dots(self):
        assert validate_email("alice.bob@sub.domain.org") is True

    def test_valid_email_with_plus(self):
        assert validate_email("alice+tag@example.com") is True

    def test_valid_email_with_numbers(self):
        assert validate_email("alice123@example456.co") is True

    def test_invalid_email_missing_at(self):
        assert validate_email("aliceexample.com") is False

    def test_invalid_email_missing_domain(self):
        assert validate_email("alice@") is False

    def test_invalid_email_missing_tld(self):
        assert validate_email("alice@example") is False

    def test_invalid_email_short_tld(self):
        assert validate_email("alice@example.c") is False

    def test_invalid_email_spaces(self):
        assert validate_email("alice @example.com") is False

    def test_invalid_email_empty_string(self):
        assert validate_email("") is False

    def test_invalid_email_none(self):
        assert validate_email(None) is False

    def test_invalid_email_non_string(self):
        assert validate_email(12345) is False

    def test_invalid_email_too_long(self):
        long_email = "a" * 250 + "@b.co"
        assert validate_email(long_email) is False


# ─── Phone Validation ──────────────────────────────────────────────────────────

class TestValidatePhone:
    """Verify phone number format validation."""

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

    def test_invalid_phone_too_short(self):
        assert validate_phone("12345") is False

    def test_invalid_phone_too_long(self):
        assert validate_phone("+1234567890123456") is False

    def test_invalid_phone_letters(self):
        assert validate_phone("+12345ABCDE") is False

    def test_invalid_phone_empty(self):
        assert validate_phone("") is False

    def test_invalid_phone_none(self):
        assert validate_phone(None) is False

    def test_invalid_phone_non_string(self):
        assert validate_phone(1234567890) is False


# ─── Amount Validation ─────────────────────────────────────────────────────────

class TestValidateAmount:
    """Verify monetary amount validation (positive, max 2 decimals)."""

    def test_valid_amount_integer(self):
        assert validate_amount(100) is True

    def test_valid_amount_two_decimals(self):
        assert validate_amount("99.99") is True

    def test_valid_amount_one_decimal(self):
        assert validate_amount("50.5") is True

    def test_valid_amount_decimal_type(self):
        assert validate_amount(Decimal("250.00")) is True

    def test_invalid_amount_zero(self):
        assert validate_amount(0) is False

    def test_invalid_amount_negative(self):
        assert validate_amount(-10) is False

    def test_invalid_amount_three_decimals(self):
        assert validate_amount("10.123") is False

    def test_invalid_amount_non_numeric_string(self):
        assert validate_amount("abc") is False

    def test_invalid_amount_empty_string(self):
        assert validate_amount("") is False

    def test_valid_amount_large(self):
        assert validate_amount("999999999.99") is True

    def test_valid_amount_small(self):
        assert validate_amount("0.01") is True


# ─── Account ID Validation ─────────────────────────────────────────────────────

class TestValidateAccountId:
    """Verify account ID format (10-12 alphanumeric)."""

    def test_valid_10_chars(self):
        assert validate_account_id("ACC1234567") is True

    def test_valid_12_chars(self):
        assert validate_account_id("ACC123456789") is True

    def test_valid_11_chars(self):
        assert validate_account_id("ACC12345678") is True

    def test_invalid_too_short(self):
        assert validate_account_id("ACC12345") is False

    def test_invalid_too_long(self):
        assert validate_account_id("ACC1234567890") is False

    def test_invalid_special_chars(self):
        assert validate_account_id("ACC-123456") is False

    def test_invalid_spaces(self):
        assert validate_account_id("ACC 123456") is False

    def test_invalid_empty(self):
        assert validate_account_id("") is False

    def test_invalid_none(self):
        assert validate_account_id(None) is False

    def test_invalid_non_string(self):
        assert validate_account_id(1234567890) is False

    def test_valid_all_numeric(self):
        assert validate_account_id("1234567890") is True

    def test_valid_all_alpha(self):
        assert validate_account_id("ABCDEFGHIJ") is True


# ─── Mask Account ID ──────────────────────────────────────────────────────────

class TestMaskAccountId:
    """Verify PII masking for account IDs."""

    def test_mask_10_char_id(self):
        result = mask_account_id("ACC1234567")
        assert result == "ACC****567"
        assert len(result) == 10

    def test_mask_12_char_id(self):
        result = mask_account_id("ACC123456789")
        assert result == "ACC******789"
        assert len(result) == 12

    def test_mask_11_char_id(self):
        result = mask_account_id("ACC12345678")
        assert result == "ACC*****678"
        assert len(result) == 11

    def test_mask_preserves_first_three_last_three(self):
        result = mask_account_id("ABCDEFGHIJ")
        assert result.startswith("ABC")
        assert result.endswith("HIJ")

    def test_mask_raises_on_invalid_id(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("SHORT")

    def test_mask_raises_on_empty(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("")

    def test_mask_raises_on_special_chars(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("ACC-12345!")
