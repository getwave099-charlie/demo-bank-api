"""Comprehensive tests for src/validators.py."""
import pytest
from decimal import Decimal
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

    def test_valid_email_basic(self):
        assert validate_email("alice@example.com") is True

    def test_valid_email_with_dots_and_plus(self):
        assert validate_email("alice.bob+tag@example.co.jp") is True

    def test_valid_email_with_percent_and_hyphen(self):
        assert validate_email("a%b-c@sub-domain.org") is True

    def test_invalid_email_missing_at_sign(self):
        assert validate_email("alice.example.com") is False

    def test_invalid_email_missing_domain(self):
        assert validate_email("alice@") is False

    def test_invalid_email_missing_tld(self):
        assert validate_email("alice@example") is False

    def test_invalid_email_double_at(self):
        assert validate_email("alice@@example.com") is False

    def test_invalid_email_none(self):
        assert validate_email(None) is False

    def test_invalid_email_empty_string(self):
        assert validate_email("") is False

    def test_invalid_email_non_string(self):
        assert validate_email(12345) is False

    def test_invalid_email_exceeds_254_characters(self):
        long_email = "a" * 243 + "@example.com"  # 255 chars
        assert validate_email(long_email) is False

    def test_valid_email_exactly_254_characters(self):
        local = "a" * 242
        email = f"{local}@example.com"  # 254 chars
        assert validate_email(email) is True

    def test_invalid_email_space_in_address(self):
        assert validate_email("alice @example.com") is False

    def test_invalid_email_single_char_tld(self):
        assert validate_email("alice@example.c") is False


# ---------------------------------------------------------------------------
# validate_phone
# ---------------------------------------------------------------------------

class TestValidatePhone:

    def test_valid_phone_10_digits(self):
        assert validate_phone("0312345678") is True

    def test_valid_phone_15_digits(self):
        assert validate_phone("012345678901234") is True

    def test_valid_phone_with_plus_prefix(self):
        assert validate_phone("+81312345678") is True

    def test_valid_phone_with_spaces(self):
        assert validate_phone("031 2345 6789") is True

    def test_valid_phone_with_hyphens(self):
        assert validate_phone("03-1234-5678") is True

    def test_valid_phone_mixed_separators(self):
        assert validate_phone("+81 3-1234-5678") is True

    def test_invalid_phone_too_short(self):
        assert validate_phone("12345") is False

    def test_invalid_phone_too_long(self):
        assert validate_phone("0123456789012345") is False  # 16 digits

    def test_invalid_phone_letters(self):
        assert validate_phone("03-ABCD-5678") is False

    def test_invalid_phone_none(self):
        assert validate_phone(None) is False

    def test_invalid_phone_empty(self):
        assert validate_phone("") is False

    def test_invalid_phone_non_string(self):
        assert validate_phone(12345) is False


# ---------------------------------------------------------------------------
# validate_amount
# ---------------------------------------------------------------------------

class TestValidateAmount:

    def test_valid_amount_integer(self):
        assert validate_amount(100) is True

    def test_valid_amount_one_decimal_place(self):
        assert validate_amount("99.5") is True

    def test_valid_amount_two_decimal_places(self):
        assert validate_amount("99.99") is True

    def test_valid_amount_decimal_type(self):
        assert validate_amount(Decimal("50.00")) is True

    def test_invalid_amount_three_decimal_places(self):
        assert validate_amount("99.999") is False

    def test_invalid_amount_zero(self):
        assert validate_amount(0) is False

    def test_invalid_amount_negative(self):
        assert validate_amount(-10) is False

    def test_invalid_amount_non_numeric_string(self):
        assert validate_amount("abc") is False

    def test_invalid_amount_none(self):
        assert validate_amount(None) is False

    def test_valid_amount_very_large(self):
        assert validate_amount("999999999999.99") is True

    def test_valid_amount_smallest_positive(self):
        assert validate_amount("0.01") is True

    def test_invalid_amount_special_float_nan_raises(self):
        """BUG: validate_amount does not gracefully handle NaN — it raises
        instead of returning False. See BUGS_FOUND.md BUG-7."""
        with pytest.raises(Exception):
            validate_amount(float("nan"))

    def test_invalid_amount_special_float_inf_raises(self):
        """BUG: validate_amount does not gracefully handle Infinity — it raises
        instead of returning False. See BUGS_FOUND.md BUG-7."""
        with pytest.raises(Exception):
            validate_amount(float("inf"))


# ---------------------------------------------------------------------------
# validate_account_id
# ---------------------------------------------------------------------------

class TestValidateAccountId:

    def test_valid_account_id_10_chars(self):
        assert validate_account_id("ACC1234567") is True

    def test_valid_account_id_12_chars(self):
        assert validate_account_id("ACC123456789") is True

    def test_valid_account_id_11_chars(self):
        assert validate_account_id("ACC12345678") is True

    def test_invalid_account_id_too_short(self):
        assert validate_account_id("ACC12345") is False  # 8 chars

    def test_invalid_account_id_too_long(self):
        assert validate_account_id("ACC1234567890") is False  # 13 chars

    def test_invalid_account_id_special_characters(self):
        assert validate_account_id("ACC-123-56") is False

    def test_invalid_account_id_none(self):
        assert validate_account_id(None) is False

    def test_invalid_account_id_empty(self):
        assert validate_account_id("") is False

    def test_invalid_account_id_non_string(self):
        assert validate_account_id(1234567890) is False

    def test_valid_account_id_all_numeric(self):
        assert validate_account_id("1234567890") is True

    def test_valid_account_id_all_alpha(self):
        assert validate_account_id("ABCDEFGHIJ") is True


# ---------------------------------------------------------------------------
# mask_account_id
# ---------------------------------------------------------------------------

class TestMaskAccountId:

    def test_mask_10_char_account_id(self):
        result = mask_account_id("ACC1234567")
        assert result == "ACC****567"

    def test_mask_12_char_account_id(self):
        result = mask_account_id("ACC123456789")
        assert result == "ACC******789"

    def test_mask_11_char_account_id(self):
        result = mask_account_id("ACC1234ABCD")
        assert result == "ACC*****BCD"

    def test_mask_preserves_first_3_and_last_3(self):
        masked = mask_account_id("XYZABC12345")
        assert masked[:3] == "XYZ"
        assert masked[-3:] == "345"

    def test_mask_invalid_id_raises_value_error(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("BAD")

    def test_mask_empty_raises_value_error(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id("")

    def test_mask_none_raises_value_error(self):
        with pytest.raises(ValueError, match="Invalid account_id"):
            mask_account_id(None)
