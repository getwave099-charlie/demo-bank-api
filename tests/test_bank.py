"""Comprehensive tests for Bank service."""
from decimal import Decimal

import pytest

from src.bank import Bank, CustomerNotFoundError, DuplicateAccountError


# ---------------------------------------------------------------------------
# Bank construction
# ---------------------------------------------------------------------------

class TestBankCreation:
    def test_create_bank(self):
        bank = Bank("TestBank")
        assert bank.name == "TestBank"
        assert bank.customers == {}
        assert bank.accounts == {}

    def test_create_bank_empty_name_raises(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank("")

    def test_create_bank_none_name_raises(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank(None)

    def test_create_bank_non_string_name_raises(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank(123)


# ---------------------------------------------------------------------------
# Customer registration
# ---------------------------------------------------------------------------

class TestRegisterCustomer:
    def test_register_customer_returns_uuid(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        assert isinstance(cid, str)
        assert len(cid) == 36  # UUID format

    def test_register_customer_stores_data(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        assert bank.customers[cid]["name"] == "Alice"
        assert bank.customers[cid]["email"] == "alice@example.com"
        assert bank.customers[cid]["phone"] == "+1234567890"
        assert bank.customers[cid]["kyc_verified"] is False

    def test_register_customer_empty_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer("", "alice@example.com", "+1234567890")

    def test_register_customer_none_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(None, "alice@example.com", "+1234567890")

    def test_register_customer_non_string_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(42, "alice@example.com", "+1234567890")

    def test_register_customer_invalid_email_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid email"):
            bank.register_customer("Alice", "not-an-email", "+1234567890")

    def test_register_customer_invalid_phone_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid phone"):
            bank.register_customer("Alice", "alice@example.com", "123")

    def test_register_multiple_customers(self):
        bank = Bank("TestBank")
        c1 = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        c2 = bank.register_customer("Bob", "bob@example.com", "+0987654321")
        assert c1 != c2
        assert len(bank.customers) == 2


# ---------------------------------------------------------------------------
# KYC verification
# ---------------------------------------------------------------------------

class TestVerifyKYC:
    def test_verify_kyc_success(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True

    def test_verify_kyc_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.verify_kyc("nonexistent-id")

    def test_verify_kyc_idempotent(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True


# ---------------------------------------------------------------------------
# Account opening
# ---------------------------------------------------------------------------

def _setup_verified_customer(bank: Bank) -> str:
    """Helper: register a customer and verify KYC."""
    cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
    bank.verify_kyc(cid)
    return cid


class TestOpenAccount:
    def test_open_account_success(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567")
        assert acc.account_id == "ACC1234567"
        assert acc.owner_name == "Alice"
        assert acc.balance == Decimal("0")
        assert "ACC1234567" in bank.accounts

    def test_open_account_with_initial_deposit(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567", Decimal("500"))
        assert acc.balance == Decimal("500")

    def test_open_account_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.open_account("fake-id", "ACC1234567")

    def test_open_account_without_kyc_raises(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Bob", "bob@example.com", "+0987654321")
        with pytest.raises(PermissionError, match="KYC"):
            bank.open_account(cid, "ACC1234567")

    def test_open_account_invalid_account_id_raises(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        with pytest.raises(ValueError, match="Invalid account ID format"):
            bank.open_account(cid, "short")

    def test_open_account_duplicate_raises(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        with pytest.raises(DuplicateAccountError, match="already exists"):
            bank.open_account(cid, "ACC1234567")

    def test_open_account_special_characters_in_id_raises(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        with pytest.raises(ValueError, match="Invalid account ID format"):
            bank.open_account(cid, "ACC-12345!")


# ---------------------------------------------------------------------------
# Account closing
# ---------------------------------------------------------------------------

class TestCloseAccount:
    def test_close_account_with_zero_balance(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        bank.close_account("ACC1234567")
        assert "ACC1234567" not in bank.accounts

    def test_close_account_nonzero_balance_raises(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        with pytest.raises(PermissionError, match="zero balance"):
            bank.close_account("ACC1234567")

    def test_close_account_not_found_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.close_account("NONEXISTENT1")


# ---------------------------------------------------------------------------
# Get account
# ---------------------------------------------------------------------------

class TestGetAccount:
    def test_get_existing_account(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        acc = bank.get_account("ACC1234567")
        assert acc.balance == Decimal("100")

    def test_get_nonexistent_account_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.get_account("DOESNTEXIST")


# ---------------------------------------------------------------------------
# Total deposits
# ---------------------------------------------------------------------------

class TestTotalDeposits:
    def test_total_deposits_empty_bank(self):
        bank = Bank("TestBank")
        assert bank.total_deposits() == Decimal("0")

    def test_total_deposits_multiple_accounts(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        bank.open_account(cid, "ACC7654321A", Decimal("250"))
        assert bank.total_deposits() == Decimal("350")

    def test_total_deposits_after_withdrawal(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567", Decimal("100"))
        acc.withdraw(Decimal("40"))
        assert bank.total_deposits() == Decimal("60")


# ---------------------------------------------------------------------------
# Find accounts by owner
# ---------------------------------------------------------------------------

class TestFindAccountsByOwner:
    def test_find_accounts_matching_owner(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        bank.open_account(cid, "ACC7654321A")
        found = bank.find_accounts_by_owner("Alice")
        assert len(found) == 2

    def test_find_accounts_case_insensitive(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        found = bank.find_accounts_by_owner("ALICE")
        assert len(found) == 1

    def test_find_accounts_no_match(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        assert bank.find_accounts_by_owner("NoMatch") == []

    def test_find_accounts_empty_name_returns_empty(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner("") == []

    def test_find_accounts_none_returns_empty(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner(None) == []
