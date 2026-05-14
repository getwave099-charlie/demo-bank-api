"""Comprehensive tests for Bank service — customer lifecycle and account management."""
import pytest
from decimal import Decimal
from src.bank import Bank, CustomerNotFoundError, DuplicateAccountError
from src.account import Account


VALID_EMAIL = "alice@example.com"
VALID_PHONE = "+12025551234"
VALID_ACCT_ID = "ACC1234567"  # 10 alphanumeric chars


# ── Bank Construction ─────────────────────────────────────────────────────────

class TestBankCreation:
    def test_create_bank(self):
        bank = Bank("TestBank")
        assert bank.name == "TestBank"
        assert bank.customers == {}
        assert bank.accounts == {}

    def test_create_bank_with_empty_name_raises(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank("")

    def test_create_bank_with_none_name_raises(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank(None)

    def test_create_bank_with_non_string_name_raises(self):
        with pytest.raises(ValueError, match="Bank name must be a non-empty string"):
            Bank(123)


# ── Customer Registration ────────────────────────────────────────────────────

class TestRegisterCustomer:
    def test_register_customer_returns_uuid(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        assert isinstance(cid, str)
        assert len(cid) == 36  # UUID format

    def test_register_customer_stores_info(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        assert bank.customers[cid]["name"] == "Alice"
        assert bank.customers[cid]["email"] == VALID_EMAIL
        assert bank.customers[cid]["phone"] == VALID_PHONE
        assert bank.customers[cid]["kyc_verified"] is False

    def test_register_customer_with_empty_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer("", VALID_EMAIL, VALID_PHONE)

    def test_register_customer_with_none_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(None, VALID_EMAIL, VALID_PHONE)

    def test_register_customer_with_non_string_name_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Customer name is required"):
            bank.register_customer(42, VALID_EMAIL, VALID_PHONE)

    def test_register_customer_with_invalid_email_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid email"):
            bank.register_customer("Alice", "not-an-email", VALID_PHONE)

    def test_register_customer_with_invalid_phone_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(ValueError, match="Invalid phone"):
            bank.register_customer("Alice", VALID_EMAIL, "123")

    def test_register_multiple_customers(self):
        bank = Bank("TestBank")
        cid1 = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        cid2 = bank.register_customer("Bob", "bob@example.com", "+12025559999")
        assert cid1 != cid2
        assert len(bank.customers) == 2


# ── KYC Verification ─────────────────────────────────────────────────────────

class TestVerifyKYC:
    def test_verify_kyc_marks_customer_verified(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True

    def test_verify_kyc_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.verify_kyc("nonexistent-id")

    def test_verify_kyc_idempotent(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True


# ── Account Opening ──────────────────────────────────────────────────────────

class TestOpenAccount:
    def _verified_customer(self, bank):
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        return cid

    def test_open_account_success(self):
        bank = Bank("TestBank")
        cid = self._verified_customer(bank)
        acc = bank.open_account(cid, VALID_ACCT_ID)
        assert isinstance(acc, Account)
        assert acc.account_id == VALID_ACCT_ID
        assert acc.owner_name == "Alice"

    def test_open_account_with_initial_deposit(self):
        bank = Bank("TestBank")
        cid = self._verified_customer(bank)
        acc = bank.open_account(cid, VALID_ACCT_ID, Decimal("500"))
        assert acc.balance == Decimal("500")

    def test_open_account_unknown_customer_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.open_account("bad-id", VALID_ACCT_ID)

    def test_open_account_without_kyc_raises(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        with pytest.raises(PermissionError, match="must complete KYC"):
            bank.open_account(cid, VALID_ACCT_ID)

    def test_open_account_invalid_account_id_raises(self):
        bank = Bank("TestBank")
        cid = self._verified_customer(bank)
        with pytest.raises(ValueError, match="Invalid account ID format"):
            bank.open_account(cid, "SHORT")

    def test_open_account_duplicate_raises(self):
        bank = Bank("TestBank")
        cid = self._verified_customer(bank)
        bank.open_account(cid, VALID_ACCT_ID)
        with pytest.raises(DuplicateAccountError, match="already exists"):
            bank.open_account(cid, VALID_ACCT_ID)

    def test_open_account_stores_in_bank(self):
        bank = Bank("TestBank")
        cid = self._verified_customer(bank)
        bank.open_account(cid, VALID_ACCT_ID)
        assert VALID_ACCT_ID in bank.accounts


# ── Account Closure ──────────────────────────────────────────────────────────

class TestCloseAccount:
    def _open_account(self, bank, acct_id=VALID_ACCT_ID, deposit=Decimal("0")):
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        return bank.open_account(cid, acct_id, deposit)

    def test_close_account_with_zero_balance(self):
        bank = Bank("TestBank")
        self._open_account(bank)
        bank.close_account(VALID_ACCT_ID)
        assert VALID_ACCT_ID not in bank.accounts

    def test_close_account_not_found_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.close_account("NONEXISTENT1")

    def test_close_account_with_nonzero_balance_raises(self):
        bank = Bank("TestBank")
        self._open_account(bank, deposit=Decimal("100"))
        with pytest.raises(PermissionError, match="zero balance"):
            bank.close_account(VALID_ACCT_ID)


# ── Account Lookup ───────────────────────────────────────────────────────────

class TestGetAccount:
    def test_get_account_returns_account(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        bank.open_account(cid, VALID_ACCT_ID)
        acc = bank.get_account(VALID_ACCT_ID)
        assert acc.account_id == VALID_ACCT_ID

    def test_get_account_not_found_raises(self):
        bank = Bank("TestBank")
        with pytest.raises(CustomerNotFoundError, match="not found"):
            bank.get_account("NONEXISTENT1")


# ── Aggregations ─────────────────────────────────────────────────────────────

class TestTotalDeposits:
    def test_total_deposits_empty_bank(self):
        bank = Bank("TestBank")
        assert bank.total_deposits() == Decimal("0")

    def test_total_deposits_sums_all_balances(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACCT000001A", Decimal("100"))
        bank.open_account(cid, "ACCT000002B", Decimal("250"))
        assert bank.total_deposits() == Decimal("350")

    def test_total_deposits_reflects_operations(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        acc = bank.open_account(cid, "ACCT000001A", Decimal("100"))
        acc.deposit(Decimal("50"))
        assert bank.total_deposits() == Decimal("150")


# ── Find Accounts by Owner ───────────────────────────────────────────────────

class TestFindAccountsByOwner:
    def test_find_accounts_by_owner_exact(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACCT000001A")
        results = bank.find_accounts_by_owner("Alice")
        assert len(results) == 1
        assert results[0].owner_name == "Alice"

    def test_find_accounts_by_owner_case_insensitive(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACCT000001A")
        results = bank.find_accounts_by_owner("alice")
        assert len(results) == 1

    def test_find_accounts_by_owner_no_match(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner("Nobody") == []

    def test_find_accounts_by_owner_empty_string_returns_empty(self):
        bank = Bank("TestBank")
        assert bank.find_accounts_by_owner("") == []

    def test_find_accounts_by_owner_multiple_accounts(self):
        bank = Bank("TestBank")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        bank.open_account(cid, "ACCT000001A")
        bank.open_account(cid, "ACCT000002B")
        results = bank.find_accounts_by_owner("Alice")
        assert len(results) == 2
