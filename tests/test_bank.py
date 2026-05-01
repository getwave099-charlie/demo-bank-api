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

    def test_create_bank_empty_name_raises_value_error(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank("")

    def test_create_bank_none_name_raises_value_error(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank(None)

    def test_create_bank_non_string_name_raises_value_error(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank(123)


# ---------------------------------------------------------------------------
# Customer registration
# ---------------------------------------------------------------------------

class TestRegisterCustomer:

    def test_register_customer_returns_id(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        assert isinstance(cid, str)
        assert len(cid) > 0

    def test_register_customer_stores_info(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        customer = bank.customers[cid]
        assert customer["name"] == "Alice"
        assert customer["email"] == "alice@example.com"
        assert customer["phone"] == "+1234567890"
        assert customer["kyc_verified"] is False

    def test_register_multiple_customers(self):
        bank = Bank("TestBank")
        cid1 = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        cid2 = bank.register_customer("Bob", "bob@example.com", "+9876543210")
        assert cid1 != cid2
        assert len(bank.customers) == 2

    def test_register_customer_empty_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer("", "a@b.com", "+1234567890")

    def test_register_customer_none_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(None, "a@b.com", "+1234567890")

    def test_register_customer_non_string_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(42, "a@b.com", "+1234567890")

    def test_register_customer_invalid_email_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid email"):
            bank.register_customer("Alice", "not-an-email", "+1234567890")

    def test_register_customer_invalid_phone_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid phone"):
            bank.register_customer("Alice", "alice@example.com", "123")


# ---------------------------------------------------------------------------
# KYC verification
# ---------------------------------------------------------------------------

class TestVerifyKYC:

    def test_verify_kyc_marks_customer(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True

    def test_verify_kyc_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.verify_kyc("nonexistent-id")


# ---------------------------------------------------------------------------
# Account opening
# ---------------------------------------------------------------------------

def _setup_verified_customer(bank: Bank, name="Alice") -> str:
    """Helper to register and KYC-verify a customer."""
    cid = bank.register_customer(name, f"{name.lower()}@example.com", "+1234567890")
    bank.verify_kyc(cid)
    return cid


class TestOpenAccount:

    def test_open_account_success(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567", Decimal("1000"))
        assert acc.balance == Decimal("1000")
        assert acc.owner_name == "Alice"
        assert "ACC1234567" in bank.accounts

    def test_open_account_zero_deposit(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567")
        assert acc.balance == Decimal("0")

    def test_open_account_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.open_account("no-such-id", "ACC1234567")

    def test_open_account_without_kyc_raises_permission_error(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Bob", "bob@example.com", "+9876543210")
        with pytest.raises(PermissionError, match="KYC"):
            bank.open_account(cid, "ACC1234567")

    def test_open_account_invalid_id_format_raises(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        with pytest.raises(ValueError, match="Invalid account ID format"):
            bank.open_account(cid, "BAD")

    def test_open_account_duplicate_raises(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        with pytest.raises(DuplicateAccountError, match="already exists"):
            bank.open_account(cid, "ACC1234567")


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

    def test_close_account_nonexistent_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.close_account("ACC0000000000")

    def test_close_account_with_positive_balance_raises(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        with pytest.raises(PermissionError, match="zero balance"):
            bank.close_account("ACC1234567")


# ---------------------------------------------------------------------------
# Get account
# ---------------------------------------------------------------------------

class TestGetAccount:

    def test_get_existing_account(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        acc = bank.get_account("ACC1234567")
        assert acc.account_id == "ACC1234567"

    def test_get_nonexistent_account_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.get_account("NONEXISTENT0")


# ---------------------------------------------------------------------------
# Total deposits
# ---------------------------------------------------------------------------

class TestTotalDeposits:

    def test_total_deposits_no_accounts(self):
        bank = Bank("TestBank")
        assert bank.total_deposits() == Decimal("0")

    def test_total_deposits_single_account(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567", Decimal("500"))
        assert bank.total_deposits() == Decimal("500")

    def test_total_deposits_multiple_accounts(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567", Decimal("500"))
        bank.open_account(cid, "ACC7654321A", Decimal("300"))
        assert bank.total_deposits() == Decimal("800")


# ---------------------------------------------------------------------------
# Find accounts by owner
# ---------------------------------------------------------------------------

class TestFindAccountsByOwner:

    def test_find_accounts_returns_matches(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank, "Alice")
        bank.open_account(cid, "ACC1234567")
        bank.open_account(cid, "ACC7654321A")
        results = bank.find_accounts_by_owner("Alice")
        assert len(results) == 2

    def test_find_accounts_case_insensitive(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank, "Alice")
        bank.open_account(cid, "ACC1234567")
        assert len(bank.find_accounts_by_owner("alice")) == 1
        assert len(bank.find_accounts_by_owner("ALICE")) == 1

    def test_find_accounts_no_match(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner("Nobody") == []

    def test_find_accounts_empty_name_returns_empty(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner("") == []

    def test_find_accounts_none_name_returns_empty(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner(None) == []
