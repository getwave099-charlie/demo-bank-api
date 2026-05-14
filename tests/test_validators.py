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


# ──────────────────────────────────────────────────────────
#  validate_email – happy path
# ──────────────────────────────────────────────────────────

def test_validate_email_standard():
    assert validate_email("alice@example.com") is True


def test_validate_email_with_dots_and_plus():
    assert validate_email("alice.bob+tag@example.co.uk") is True


def test_validate_email_numeric_local():
    assert validate_email("123@domain.org") is True


# ──────────────────────────────────────────────────────────
#  validate_email – error paths
# ──────────────────────────────────────────────────────────

def test_validate_email_empty_string():
    assert validate_email("") is False


def test_validate_email_none():
    assert validate_email(None) is False


def test_validate_email_non_string():
    assert validate_email(12345) is False


def test_validate_email_missing_at():
    assert validate_email("aliceexample.com") is False


def test_validate_email_missing_domain():
    assert validate_email("alice@") is False


def test_validate_email_too_long():
    long_email = "a" * 250 + "@b.co"
    assert validate_email(long_email) is False


def test_validate_email_single_char_tld():
    assert validate_email("alice@example.c") is False


# ──────────────────────────────────────────────────────────
#  validate_phone – happy path
# ──────────────────────────────────────────────────────────

def test_validate_phone_10_digits():
    assert validate_phone("1234567890") is True


def test_validate_phone_with_plus():
    assert validate_phone("+12345678901") is True


def test_validate_phone_15_digits():
    assert validate_phone("123456789012345") is True


def test_validate_phone_with_spaces():
    assert validate_phone("123 456 7890") is True


def test_validate_phone_with_dashes():
    assert validate_phone("123-456-7890") is True


# ──────────────────────────────────────────────────────────
#  validate_phone – error paths
# ──────────────────────────────────────────────────────────

def test_validate_phone_empty():
    assert validate_phone("") is False


def test_validate_phone_none():
    assert validate_phone(None) is False


def test_validate_phone_non_string():
    assert validate_phone(1234567890) is False


def test_validate_phone_too_short():
    assert validate_phone("12345") is False


def test_validate_phone_too_long():
    assert validate_phone("1234567890123456") is False


def test_validate_phone_with_letters():
    assert validate_phone("123456789a") is False


# ──────────────────────────────────────────────────────────
#  validate_amount – happy path
# ──────────────────────────────────────────────────────────

def test_validate_amount_whole_number():
    assert validate_amount(Decimal("100")) is True


def test_validate_amount_two_decimals():
    assert validate_amount(Decimal("99.99")) is True


def test_validate_amount_one_decimal():
    assert validate_amount(Decimal("50.5")) is True


def test_validate_amount_integer_input():
    assert validate_amount(42) is True


def test_validate_amount_string_input():
    assert validate_amount("100.00") is True


# ──────────────────────────────────────────────────────────
#  validate_amount – error paths
# ──────────────────────────────────────────────────────────

def test_validate_amount_zero():
    assert validate_amount(Decimal("0")) is False


def test_validate_amount_negative():
    assert validate_amount(Decimal("-10")) is False


def test_validate_amount_three_decimal_places():
    assert validate_amount(Decimal("10.123")) is False


def test_validate_amount_non_numeric_string():
    assert validate_amount("not_a_number") is False


def test_validate_amount_none():
    assert validate_amount(None) is False


# ──────────────────────────────────────────────────────────
#  validate_account_id – happy path
# ──────────────────────────────────────────────────────────

def test_validate_account_id_10_chars():
    assert validate_account_id("ACC1234567") is True


def test_validate_account_id_12_chars():
    assert validate_account_id("ACC123456789") is True


def test_validate_account_id_11_chars():
    assert validate_account_id("ACC12345678") is True


# ──────────────────────────────────────────────────────────
#  validate_account_id – error paths
# ──────────────────────────────────────────────────────────

def test_validate_account_id_too_short():
    assert validate_account_id("ACC123") is False


def test_validate_account_id_too_long():
    assert validate_account_id("ACC1234567890") is False


def test_validate_account_id_with_special_chars():
    assert validate_account_id("ACC-123-67") is False


def test_validate_account_id_empty():
    assert validate_account_id("") is False


def test_validate_account_id_none():
    assert validate_account_id(None) is False


def test_validate_account_id_non_string():
    assert validate_account_id(1234567890) is False


# ──────────────────────────────────────────────────────────
#  mask_account_id
# ──────────────────────────────────────────────────────────

def test_mask_account_id_10_chars():
    masked = mask_account_id("ACC1234567")
    assert masked == "ACC****567"


def test_mask_account_id_12_chars():
    masked = mask_account_id("ACC123456789")
    assert masked == "ACC******789"


def test_mask_account_id_invalid_raises():
    with pytest.raises(ValueError, match="Invalid account_id"):
        mask_account_id("short")
