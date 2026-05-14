"""Comprehensive tests for Bank service orchestration."""
from decimal import Decimal
import pytest
from src.bank import Bank, CustomerNotFoundError, DuplicateAccountError


# ──────────────────────────────────────────────────────────
#  Bank construction
# ──────────────────────────────────────────────────────────

def test_create_bank():
    bank = Bank("TestBank")
    assert bank.name == "TestBank"
    assert bank.customers == {}
    assert bank.accounts == {}


def test_create_bank_empty_name_raises():
    with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
        Bank("")


def test_create_bank_non_string_name_raises():
    with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
        Bank(123)


# ──────────────────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────────────────

def _bank_with_verified_customer():
    """Return a Bank, customer_id for a KYC-verified customer."""
    bank = Bank("TestBank")
    cid = bank.register_customer("Alice", "alice@example.com", "1234567890")
    bank.verify_kyc(cid)
    return bank, cid


# ──────────────────────────────────────────────────────────
#  register_customer
# ──────────────────────────────────────────────────────────

def test_register_customer_returns_uuid():
    bank = Bank("TestBank")
    cid = bank.register_customer("Alice", "alice@example.com", "1234567890")
    assert isinstance(cid, str)
    assert len(cid) == 36  # UUID length


def test_register_customer_stores_info():
    bank = Bank("TestBank")
    cid = bank.register_customer("Alice", "alice@example.com", "1234567890")
    info = bank.customers[cid]
    assert info["name"] == "Alice"
    assert info["email"] == "alice@example.com"
    assert info["kyc_verified"] is False


def test_register_customer_empty_name_raises():
    bank = Bank("TestBank")
    with pytest.raises(ValueError, match="Customer name is required"):
        bank.register_customer("", "a@b.com", "1234567890")


def test_register_customer_non_string_name_raises():
    bank = Bank("TestBank")
    with pytest.raises(ValueError, match="Customer name is required"):
        bank.register_customer(None, "a@b.com", "1234567890")


def test_register_customer_invalid_email_raises():
    bank = Bank("TestBank")
    with pytest.raises(ValueError, match="Invalid email"):
        bank.register_customer("Alice", "not-an-email", "1234567890")


def test_register_customer_invalid_phone_raises():
    bank = Bank("TestBank")
    with pytest.raises(ValueError, match="Invalid phone"):
        bank.register_customer("Alice", "alice@example.com", "123")


# ──────────────────────────────────────────────────────────
#  verify_kyc
# ──────────────────────────────────────────────────────────

def test_verify_kyc_sets_flag():
    bank = Bank("TestBank")
    cid = bank.register_customer("Alice", "alice@example.com", "1234567890")
    bank.verify_kyc(cid)
    assert bank.customers[cid]["kyc_verified"] is True


def test_verify_kyc_unknown_customer_raises():
    bank = Bank("TestBank")
    with pytest.raises(CustomerNotFoundError, match="not found"):
        bank.verify_kyc("nonexistent-id")


# ──────────────────────────────────────────────────────────
#  open_account – happy path
# ──────────────────────────────────────────────────────────

def test_open_account_success():
    bank, cid = _bank_with_verified_customer()
    acc = bank.open_account(cid, "ACC1234567", Decimal("500"))
    assert acc.balance == Decimal("500")
    assert acc.owner_name == "Alice"
    assert "ACC1234567" in bank.accounts


def test_open_account_zero_deposit():
    bank, cid = _bank_with_verified_customer()
    acc = bank.open_account(cid, "ACC1234567")
    assert acc.balance == Decimal("0")


# ──────────────────────────────────────────────────────────
#  open_account – error paths
# ──────────────────────────────────────────────────────────

def test_open_account_customer_not_found_raises():
    bank = Bank("TestBank")
    with pytest.raises(CustomerNotFoundError, match="not found"):
        bank.open_account("no-such-id", "ACC1234567")


def test_open_account_without_kyc_raises():
    bank = Bank("TestBank")
    cid = bank.register_customer("Alice", "alice@example.com", "1234567890")
    with pytest.raises(PermissionError, match="KYC"):
        bank.open_account(cid, "ACC1234567")


def test_open_account_invalid_id_format_raises():
    bank, cid = _bank_with_verified_customer()
    with pytest.raises(ValueError, match="Invalid account ID format"):
        bank.open_account(cid, "SHORT")


def test_open_account_duplicate_id_raises():
    bank, cid = _bank_with_verified_customer()
    bank.open_account(cid, "ACC1234567")
    with pytest.raises(DuplicateAccountError, match="already exists"):
        bank.open_account(cid, "ACC1234567")


# ──────────────────────────────────────────────────────────
#  close_account
# ──────────────────────────────────────────────────────────

def test_close_account_success():
    bank, cid = _bank_with_verified_customer()
    bank.open_account(cid, "ACC1234567", Decimal("0"))
    bank.close_account("ACC1234567")
    assert "ACC1234567" not in bank.accounts


def test_close_account_not_found_raises():
    bank = Bank("TestBank")
    with pytest.raises(CustomerNotFoundError, match="not found"):
        bank.close_account("ACC9999999")


def test_close_account_nonzero_balance_raises():
    bank, cid = _bank_with_verified_customer()
    bank.open_account(cid, "ACC1234567", Decimal("100"))
    with pytest.raises(PermissionError, match="zero balance"):
        bank.close_account("ACC1234567")


# ──────────────────────────────────────────────────────────
#  get_account
# ──────────────────────────────────────────────────────────

def test_get_account_success():
    bank, cid = _bank_with_verified_customer()
    bank.open_account(cid, "ACC1234567")
    acc = bank.get_account("ACC1234567")
    assert acc.account_id == "ACC1234567"


def test_get_account_not_found_raises():
    bank = Bank("TestBank")
    with pytest.raises(CustomerNotFoundError, match="not found"):
        bank.get_account("NOPE123456")


# ──────────────────────────────────────────────────────────
#  total_deposits
# ──────────────────────────────────────────────────────────

def test_total_deposits_empty_bank():
    bank = Bank("TestBank")
    assert bank.total_deposits() == Decimal("0")


def test_total_deposits_multiple_accounts():
    bank, cid = _bank_with_verified_customer()
    bank.open_account(cid, "ACC1234567", Decimal("200"))
    bank.open_account(cid, "ACC7654321A", Decimal("300"))
    assert bank.total_deposits() == Decimal("500")


# ──────────────────────────────────────────────────────────
#  find_accounts_by_owner
# ──────────────────────────────────────────────────────────

def test_find_accounts_by_owner_match():
    bank, cid = _bank_with_verified_customer()
    bank.open_account(cid, "ACC1234567")
    results = bank.find_accounts_by_owner("Alice")
    assert len(results) == 1


def test_find_accounts_by_owner_case_insensitive():
    bank, cid = _bank_with_verified_customer()
    bank.open_account(cid, "ACC1234567")
    results = bank.find_accounts_by_owner("alice")
    assert len(results) == 1


def test_find_accounts_by_owner_no_match():
    bank, cid = _bank_with_verified_customer()
    bank.open_account(cid, "ACC1234567")
    results = bank.find_accounts_by_owner("Bob")
    assert results == []


def test_find_accounts_by_owner_empty_string():
    bank = Bank("TestBank")
    assert bank.find_accounts_by_owner("") == []
