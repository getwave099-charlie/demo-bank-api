"""Comprehensive tests for src/bank.py."""
import pytest
from decimal import Decimal
from src.bank import Bank, CustomerNotFoundError, DuplicateAccountError


# ---------------------------------------------------------------------------
# Bank init
# ---------------------------------------------------------------------------

class TestBankInit:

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
# Helpers
# ---------------------------------------------------------------------------

def _setup_verified_customer(bank: Bank) -> str:
    """Register and KYC-verify a customer; return customer_id."""
    cid = bank.register_customer("Taro Yamada", "taro@example.com", "+81312345678")
    bank.verify_kyc(cid)
    return cid


# ---------------------------------------------------------------------------
# register_customer
# ---------------------------------------------------------------------------

class TestRegisterCustomer:

    def test_register_customer_returns_id(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+81312345678")
        assert isinstance(cid, str)
        assert len(cid) > 0

    def test_register_customer_stores_info(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+81312345678")
        assert bank.customers[cid]["name"] == "Alice"
        assert bank.customers[cid]["kyc_verified"] is False

    def test_register_customer_empty_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer("", "alice@example.com", "+81312345678")

    def test_register_customer_none_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(None, "alice@example.com", "+81312345678")

    def test_register_customer_non_string_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(42, "alice@example.com", "+81312345678")

    def test_register_customer_invalid_email_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid email"):
            bank.register_customer("Alice", "not-an-email", "+81312345678")

    def test_register_customer_invalid_phone_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid phone"):
            bank.register_customer("Alice", "alice@example.com", "123")


# ---------------------------------------------------------------------------
# verify_kyc
# ---------------------------------------------------------------------------

class TestVerifyKyc:

    def test_verify_kyc_sets_flag(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+81312345678")
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True

    def test_verify_kyc_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.verify_kyc("nonexistent-id")


# ---------------------------------------------------------------------------
# open_account
# ---------------------------------------------------------------------------

class TestOpenAccount:

    def test_open_account_success(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567", Decimal("1000"))
        assert acc.balance == Decimal("1000")
        assert acc.owner_name == "Taro Yamada"
        assert "ACC1234567" in bank.accounts

    def test_open_account_zero_deposit(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567")
        assert acc.balance == Decimal("0")

    def test_open_account_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.open_account("bad-id", "ACC1234567")

    def test_open_account_without_kyc_raises(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", "alice@example.com", "+81312345678")
        with pytest.raises(PermissionError, match="KYC"):
            bank.open_account(cid, "ACC1234567")

    def test_open_account_invalid_account_id_raises(self):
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
# close_account
# ---------------------------------------------------------------------------

class TestCloseAccount:

    def test_close_account_success(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        bank.close_account("ACC1234567")
        assert "ACC1234567" not in bank.accounts

    def test_close_account_not_found_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.close_account("ACC9999999")

    def test_close_account_nonzero_balance_raises(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        with pytest.raises(PermissionError, match="zero balance"):
            bank.close_account("ACC1234567")


# ---------------------------------------------------------------------------
# get_account
# ---------------------------------------------------------------------------

class TestGetAccount:

    def test_get_account_success(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        acc = bank.get_account("ACC1234567")
        assert acc.account_id == "ACC1234567"

    def test_get_account_not_found_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.get_account("DOESNOTEXIST")


# ---------------------------------------------------------------------------
# total_deposits
# ---------------------------------------------------------------------------

class TestTotalDeposits:

    def test_total_deposits_no_accounts(self):
        bank = Bank("TestBank")
        assert bank.total_deposits() == Decimal("0")

    def test_total_deposits_sums_balances(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        bank.open_account(cid, "ACC7654321", Decimal("200"))
        assert bank.total_deposits() == Decimal("300")

    def test_total_deposits_after_withdrawal(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        acc = bank.open_account(cid, "ACC1234567", Decimal("500"))
        acc.withdraw(Decimal("200"))
        assert bank.total_deposits() == Decimal("300")


# ---------------------------------------------------------------------------
# find_accounts_by_owner
# ---------------------------------------------------------------------------

class TestFindAccountsByOwner:

    def test_find_by_owner_returns_matches(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        bank.open_account(cid, "ACC7654321")
        results = bank.find_accounts_by_owner("Taro Yamada")
        assert len(results) == 2

    def test_find_by_owner_case_insensitive(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        results = bank.find_accounts_by_owner("taro yamada")
        assert len(results) == 1

    def test_find_by_owner_no_match(self):
        bank = Bank("TestBank")
        cid = _setup_verified_customer(bank)
        bank.open_account(cid, "ACC1234567")
        results = bank.find_accounts_by_owner("Nobody")
        assert results == []

    def test_find_by_owner_empty_string_returns_empty(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner("") == []

    def test_find_by_owner_none_returns_empty(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner(None) == []
