"""Comprehensive tests for Bank service orchestration."""
from decimal import Decimal

import pytest

from src.bank import Bank, CustomerNotFoundError, DuplicateAccountError


# ---------------------------------------------------------------------------
# Bank construction
# ---------------------------------------------------------------------------

class TestBankCreation:

    def test_create_bank(self):
        bank = Bank("BoA")
        assert bank.name == "BoA"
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
        bank = Bank("BoA")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        assert isinstance(cid, str)
        assert len(cid) == 36  # UUID format

    def test_register_customer_stores_info(self):
        bank = Bank("BoA")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        assert bank.customers[cid]["name"] == "Alice"
        assert bank.customers[cid]["email"] == "alice@example.com"
        assert bank.customers[cid]["kyc_verified"] is False

    def test_register_customer_empty_name_raises(self):
        bank = Bank("BoA")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer("", "alice@example.com", "+1234567890")

    def test_register_customer_none_name_raises(self):
        bank = Bank("BoA")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(None, "alice@example.com", "+1234567890")

    def test_register_customer_non_string_name_raises(self):
        bank = Bank("BoA")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(42, "alice@example.com", "+1234567890")

    def test_register_customer_invalid_email_raises(self):
        bank = Bank("BoA")
        with pytest.raises(ValueError, match="Invalid email"):
            bank.register_customer("Alice", "not-an-email", "+1234567890")

    def test_register_customer_invalid_phone_raises(self):
        bank = Bank("BoA")
        with pytest.raises(ValueError, match="Invalid phone"):
            bank.register_customer("Alice", "alice@example.com", "123")


# ---------------------------------------------------------------------------
# KYC verification
# ---------------------------------------------------------------------------

class TestVerifyKYC:

    def test_verify_kyc_sets_flag(self):
        bank = Bank("BoA")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True

    def test_verify_kyc_unknown_customer_raises(self):
        bank = Bank("BoA")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.verify_kyc("nonexistent-id")


# ---------------------------------------------------------------------------
# Open account
# ---------------------------------------------------------------------------

class TestOpenAccount:

    def _kyc_customer(self, bank: Bank) -> str:
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        return cid

    def test_open_account_happy_path(self):
        bank = Bank("BoA")
        cid = self._kyc_customer(bank)
        acc = bank.open_account(cid, "ACC1234567")
        assert acc.account_id == "ACC1234567"
        assert acc.owner_name == "Alice"
        assert acc.balance == Decimal("0")
        assert "ACC1234567" in bank.accounts

    def test_open_account_with_initial_deposit(self):
        bank = Bank("BoA")
        cid = self._kyc_customer(bank)
        acc = bank.open_account(cid, "ACC1234567", Decimal("500"))
        assert acc.balance == Decimal("500")

    def test_open_account_without_kyc_raises_permission_error(self):
        bank = Bank("BoA")
        cid = bank.register_customer("Bob", "bob@example.com", "+9876543210")
        with pytest.raises(PermissionError, match="KYC"):
            bank.open_account(cid, "ACC1234567")

    def test_open_account_unknown_customer_raises(self):
        bank = Bank("BoA")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.open_account("bad-id", "ACC1234567")

    def test_open_account_invalid_id_format_raises(self):
        bank = Bank("BoA")
        cid = self._kyc_customer(bank)
        with pytest.raises(ValueError, match="Invalid account ID"):
            bank.open_account(cid, "short")

    def test_open_account_duplicate_id_raises(self):
        bank = Bank("BoA")
        cid = self._kyc_customer(bank)
        bank.open_account(cid, "ACC1234567")
        with pytest.raises(DuplicateAccountError, match="already exists"):
            bank.open_account(cid, "ACC1234567")


# ---------------------------------------------------------------------------
# Close account
# ---------------------------------------------------------------------------

class TestCloseAccount:

    def _setup_account(self, bank: Bank, balance=Decimal("0")) -> str:
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567", balance)
        return "ACC1234567"

    def test_close_account_zero_balance(self):
        bank = Bank("BoA")
        aid = self._setup_account(bank)
        bank.close_account(aid)
        assert aid not in bank.accounts

    def test_close_account_nonzero_balance_raises(self):
        bank = Bank("BoA")
        aid = self._setup_account(bank, Decimal("100"))
        with pytest.raises(PermissionError, match="zero balance"):
            bank.close_account(aid)

    def test_close_account_nonexistent_raises(self):
        bank = Bank("BoA")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.close_account("NOSUCHACCNT")


# ---------------------------------------------------------------------------
# Get account
# ---------------------------------------------------------------------------

class TestGetAccount:

    def test_get_account_returns_account(self):
        bank = Bank("BoA")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567")
        acc = bank.get_account("ACC1234567")
        assert acc.account_id == "ACC1234567"

    def test_get_account_nonexistent_raises(self):
        bank = Bank("BoA")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.get_account("NOSUCHACCNT")


# ---------------------------------------------------------------------------
# Total deposits
# ---------------------------------------------------------------------------

class TestTotalDeposits:

    def test_total_deposits_empty_bank(self):
        bank = Bank("BoA")
        assert bank.total_deposits() == Decimal("0")

    def test_total_deposits_multiple_accounts(self):
        bank = Bank("BoA")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACCT0000001", Decimal("100"))
        bank.open_account(cid, "ACCT0000002", Decimal("250"))
        assert bank.total_deposits() == Decimal("350")

    def test_total_deposits_reflects_transactions(self):
        bank = Bank("BoA")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        acc = bank.open_account(cid, "ACCT0000001", Decimal("100"))
        acc.deposit(Decimal("50"))
        assert bank.total_deposits() == Decimal("150")


# ---------------------------------------------------------------------------
# Find accounts by owner
# ---------------------------------------------------------------------------

class TestFindAccountsByOwner:

    def test_find_accounts_by_owner(self):
        bank = Bank("BoA")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACCT0000001")
        bank.open_account(cid, "ACCT0000002")
        found = bank.find_accounts_by_owner("Alice")
        assert len(found) == 2

    def test_find_accounts_case_insensitive(self):
        bank = Bank("BoA")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACCT0000001")
        found = bank.find_accounts_by_owner("alice")
        assert len(found) == 1

    def test_find_accounts_no_match(self):
        bank = Bank("BoA")
        assert bank.find_accounts_by_owner("Nobody") == []

    def test_find_accounts_empty_name_returns_empty(self):
        bank = Bank("BoA")
        assert bank.find_accounts_by_owner("") == []

    def test_find_accounts_none_name_returns_empty(self):
        bank = Bank("BoA")
        assert bank.find_accounts_by_owner(None) == []
