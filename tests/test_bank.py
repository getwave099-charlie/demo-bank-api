"""Comprehensive tests for the Bank service layer."""
from decimal import Decimal

import pytest

from src.bank import Bank, CustomerNotFoundError, DuplicateAccountError
from src.account import Account, InvalidAmountError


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

    def test_register_customer_stores_info(self):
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


# ---------------------------------------------------------------------------
# KYC verification
# ---------------------------------------------------------------------------

class TestKYC:

    def test_verify_kyc_sets_flag(self):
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

class TestOpenAccount:

    @pytest.fixture
    def bank_with_kyc_customer(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        return bank, cid

    def test_open_account_happy_path(self, bank_with_kyc_customer):
        bank, cid = bank_with_kyc_customer
        acc = bank.open_account(cid, "ACC1234567", Decimal("500"))
        assert isinstance(acc, Account)
        assert acc.balance == Decimal("500")
        assert "ACC1234567" in bank.accounts

    def test_open_account_default_zero_balance(self, bank_with_kyc_customer):
        bank, cid = bank_with_kyc_customer
        acc = bank.open_account(cid, "ACC1234567")
        assert acc.balance == Decimal("0")

    def test_open_account_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError):
            bank.open_account("no-such-id", "ACC1234567")

    def test_open_account_without_kyc_raises(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Bob", "bob@example.com", "+9876543210")
        with pytest.raises(PermissionError, match="KYC"):
            bank.open_account(cid, "ACC1234567")

    def test_open_account_invalid_id_format_raises(self, bank_with_kyc_customer):
        bank, cid = bank_with_kyc_customer
        with pytest.raises(ValueError, match="Invalid account ID format"):
            bank.open_account(cid, "short")

    def test_open_account_duplicate_id_raises(self, bank_with_kyc_customer):
        bank, cid = bank_with_kyc_customer
        bank.open_account(cid, "ACC1234567")
        with pytest.raises(DuplicateAccountError, match="already exists"):
            bank.open_account(cid, "ACC1234567")


# ---------------------------------------------------------------------------
# Account closing
# ---------------------------------------------------------------------------

class TestCloseAccount:

    @pytest.fixture
    def bank_with_account(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567")
        return bank

    def test_close_account_zero_balance(self, bank_with_account):
        bank = bank_with_account
        bank.close_account("ACC1234567")
        assert "ACC1234567" not in bank.accounts

    def test_close_account_not_found_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.close_account("NONEXISTENT1")

    def test_close_account_nonzero_balance_raises(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        with pytest.raises(PermissionError, match="zero balance"):
            bank.close_account("ACC1234567")


# ---------------------------------------------------------------------------
# get_account
# ---------------------------------------------------------------------------

class TestGetAccount:

    def test_get_account_happy_path(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567")
        acc = bank.get_account("ACC1234567")
        assert acc.account_id == "ACC1234567"

    def test_get_account_not_found_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.get_account("NONEXISTENT1")


# ---------------------------------------------------------------------------
# total_deposits
# ---------------------------------------------------------------------------

class TestTotalDeposits:

    def test_total_deposits_no_accounts(self):
        bank = Bank("TestBank")
        assert bank.total_deposits() == Decimal("0")

    def test_total_deposits_multiple_accounts(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        bank.open_account(cid, "ACC7654321A", Decimal("200"))
        assert bank.total_deposits() == Decimal("300")


# ---------------------------------------------------------------------------
# find_accounts_by_owner
# ---------------------------------------------------------------------------

class TestFindAccountsByOwner:

    @pytest.fixture
    def bank_with_accounts(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        bank.open_account(cid, "ACC7654321A", Decimal("200"))
        return bank

    def test_find_accounts_case_insensitive(self, bank_with_accounts):
        results = bank_with_accounts.find_accounts_by_owner("alice")
        assert len(results) == 2

    def test_find_accounts_exact_match(self, bank_with_accounts):
        results = bank_with_accounts.find_accounts_by_owner("Alice")
        assert len(results) == 2

    def test_find_accounts_no_match(self, bank_with_accounts):
        results = bank_with_accounts.find_accounts_by_owner("Bob")
        assert results == []

    def test_find_accounts_empty_string_returns_empty(self, bank_with_accounts):
        results = bank_with_accounts.find_accounts_by_owner("")
        assert results == []

    def test_find_accounts_none_returns_empty(self, bank_with_accounts):
        results = bank_with_accounts.find_accounts_by_owner(None)
        assert results == []
