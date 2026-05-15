"""Comprehensive tests for Bank service."""
from decimal import Decimal
import pytest
from src.bank import Bank, CustomerNotFoundError, DuplicateAccountError


# ─── Bank Initialization ──────────────────────────────────────────────────────

class TestBankInit:
    """Verify Bank construction and validation."""

    def test_create_bank_with_valid_name(self):
        bank = Bank("TestBank")
        assert bank.name == "TestBank"
        assert bank.customers == {}
        assert bank.accounts == {}

    def test_create_bank_raises_on_empty_name(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank("")

    def test_create_bank_raises_on_none_name(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank(None)

    def test_create_bank_raises_on_non_string_name(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank(123)


# ─── Customer Registration ────────────────────────────────────────────────────

class TestRegisterCustomer:
    """Verify customer registration validation and happy path."""

    def test_register_customer_returns_uuid(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        assert isinstance(cid, str)
        assert len(cid) == 36  # UUID format

    def test_register_customer_stores_info(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        customer = bank.customers[cid]
        assert customer["name"] == "Alice"
        assert customer["email"] == "alice@example.com"
        assert customer["kyc_verified"] is False

    def test_register_customer_raises_on_empty_name(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer("", "alice@example.com", "+1234567890")

    def test_register_customer_raises_on_none_name(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(None, "alice@example.com", "+1234567890")

    def test_register_customer_raises_on_invalid_email(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid email"):
            bank.register_customer("Alice", "not-an-email", "+1234567890")

    def test_register_customer_raises_on_invalid_phone(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid phone"):
            bank.register_customer("Alice", "alice@example.com", "123")

    def test_register_multiple_customers(self):
        bank = Bank("TestBank")
        cid1 = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        cid2 = bank.register_customer("Bob", "bob@example.com", "+0987654321")
        assert cid1 != cid2


# ─── KYC Verification ─────────────────────────────────────────────────────────

class TestVerifyKYC:
    """Verify KYC workflow."""

    def test_verify_kyc_success(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True

    def test_verify_kyc_raises_for_unknown_customer(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.verify_kyc("nonexistent-id")


# ─── Open Account ─────────────────────────────────────────────────────────────

class TestOpenAccount:
    """Verify account opening with all business rules."""

    def _setup_verified_customer(self, bank):
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        return cid

    def test_open_account_success(self):
        bank = Bank("TestBank")
        cid = self._setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567", Decimal("100"))
        assert acc.balance == Decimal("100")
        assert acc.owner_name == "Alice"
        assert "ACC1234567" in bank.accounts

    def test_open_account_with_zero_deposit(self):
        bank = Bank("TestBank")
        cid = self._setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567")
        assert acc.balance == Decimal("0")

    def test_open_account_raises_for_unknown_customer(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.open_account("fake-id", "ACC1234567")

    def test_open_account_raises_without_kyc(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        with pytest.raises(PermissionError, match="KYC"):
            bank.open_account(cid, "ACC1234567")

    def test_open_account_raises_on_invalid_account_id(self):
        bank = Bank("TestBank")
        cid = self._setup_verified_customer(bank)
        with pytest.raises(ValueError, match="Invalid account ID format"):
            bank.open_account(cid, "SHORT")

    def test_open_account_raises_on_duplicate_account(self):
        bank = Bank("TestBank")
        cid = self._setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        with pytest.raises(DuplicateAccountError, match="already exists"):
            bank.open_account(cid, "ACC1234567")


# ─── Close Account ─────────────────────────────────────────────────────────────

class TestCloseAccount:
    """Verify account closure rules."""

    def test_close_account_success(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567", Decimal("0"))
        bank.close_account("ACC1234567")
        assert "ACC1234567" not in bank.accounts

    def test_close_account_raises_for_unknown_account(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.close_account("NONEXISTENT1")

    def test_close_account_raises_for_nonzero_balance(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567", Decimal("50"))
        with pytest.raises(PermissionError, match="zero balance"):
            bank.close_account("ACC1234567")


# ─── Get Account ───────────────────────────────────────────────────────────────

class TestGetAccount:
    """Verify account retrieval."""

    def test_get_account_success(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567")
        acc = bank.get_account("ACC1234567")
        assert acc.account_id == "ACC1234567"

    def test_get_account_raises_for_unknown(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.get_account("DOESNTEXIST")


# ─── Total Deposits ───────────────────────────────────────────────────────────

class TestTotalDeposits:
    """Verify sum of all account balances."""

    def test_total_deposits_empty(self):
        bank = Bank("TestBank")
        assert bank.total_deposits() == Decimal("0")

    def test_total_deposits_multiple_accounts(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        bank.open_account(cid, "ACC7654321", Decimal("200"))
        assert bank.total_deposits() == Decimal("300")

    def test_total_deposits_after_withdrawal(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        acc = bank.open_account(cid, "ACC1234567", Decimal("100"))
        acc.withdraw(Decimal("25"))
        assert bank.total_deposits() == Decimal("75")


# ─── Find Accounts by Owner ───────────────────────────────────────────────────

class TestFindAccountsByOwner:
    """Verify owner-based search."""

    def test_find_accounts_by_owner_returns_matches(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567")
        bank.open_account(cid, "ACC7654321")
        results = bank.find_accounts_by_owner("Alice")
        assert len(results) == 2

    def test_find_accounts_by_owner_case_insensitive(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+1234567890")
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACC1234567")
        results = bank.find_accounts_by_owner("alice")
        assert len(results) == 1

    def test_find_accounts_by_owner_no_match(self):
        bank = Bank("TestBank")
        results = bank.find_accounts_by_owner("Nobody")
        assert results == []

    def test_find_accounts_by_owner_empty_string(self):
        bank = Bank("TestBank")
        results = bank.find_accounts_by_owner("")
        assert results == []
