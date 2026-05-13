"""Comprehensive tests for src/bank.py."""
import pytest
from decimal import Decimal
from src.bank import Bank, CustomerNotFoundError, DuplicateAccountError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

VALID_EMAIL = "alice@example.com"
VALID_PHONE = "+11234567890"
VALID_ACCOUNT_ID = "ACC1234567"


def _bank_with_kyc_customer(bank_name="TestBank", customer_name="Alice"):
    """Return a Bank with a single registered + KYC-verified customer."""
    bank = Bank(bank_name)
    cid = bank.register_customer(customer_name, VALID_EMAIL, VALID_PHONE)
    bank.verify_kyc(cid)
    return bank, cid


# ---------------------------------------------------------------------------
# Bank construction
# ---------------------------------------------------------------------------

class TestBankInit:

    def test_create_bank(self):
        bank = Bank("MyBank")
        assert bank.name == "MyBank"

    def test_empty_name_raises_value_error(self):
        with pytest.raises(ValueError):
            Bank("")

    def test_none_name_raises_value_error(self):
        with pytest.raises(ValueError):
            Bank(None)

    def test_non_string_name_raises_value_error(self):
        with pytest.raises(ValueError):
            Bank(123)


# ---------------------------------------------------------------------------
# register_customer
# ---------------------------------------------------------------------------

class TestRegisterCustomer:

    def test_register_returns_uuid_string(self):
        bank = Bank("B")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        assert isinstance(cid, str)
        assert len(cid) == 36  # UUID4 format

    def test_register_stores_customer_data(self):
        bank = Bank("B")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        customer = bank.customers[cid]
        assert customer["name"] == "Alice"
        assert customer["kyc_verified"] is False

    def test_register_empty_name_raises_value_error(self):
        bank = Bank("B")
        with pytest.raises(ValueError):
            bank.register_customer("", VALID_EMAIL, VALID_PHONE)

    def test_register_non_string_name_raises_value_error(self):
        bank = Bank("B")
        with pytest.raises(ValueError):
            bank.register_customer(None, VALID_EMAIL, VALID_PHONE)

    def test_register_invalid_email_raises_value_error(self):
        bank = Bank("B")
        with pytest.raises(ValueError, match="Invalid email"):
            bank.register_customer("Alice", "bad-email", VALID_PHONE)

    def test_register_invalid_phone_raises_value_error(self):
        bank = Bank("B")
        with pytest.raises(ValueError, match="Invalid phone"):
            bank.register_customer("Alice", VALID_EMAIL, "123")


# ---------------------------------------------------------------------------
# verify_kyc
# ---------------------------------------------------------------------------

class TestVerifyKYC:

    def test_verify_kyc_success(self):
        bank = Bank("B")
        cid = bank.register_customer("Alice", VALID_EMAIL, VALID_PHONE)
        bank.verify_kyc(cid)
        assert bank.customers[cid]["kyc_verified"] is True

    def test_verify_kyc_unknown_customer_raises_error(self):
        bank = Bank("B")
        with pytest.raises(CustomerNotFoundError):
            bank.verify_kyc("nonexistent-id")


# ---------------------------------------------------------------------------
# open_account
# ---------------------------------------------------------------------------

class TestOpenAccount:

    def test_open_account_success(self):
        bank, cid = _bank_with_kyc_customer()
        acc = bank.open_account(cid, VALID_ACCOUNT_ID, Decimal("500"))
        assert acc.balance == Decimal("500")
        assert acc.owner_name == "Alice"
        assert VALID_ACCOUNT_ID in bank.accounts

    def test_open_account_zero_initial_deposit(self):
        bank, cid = _bank_with_kyc_customer()
        acc = bank.open_account(cid, VALID_ACCOUNT_ID)
        assert acc.balance == Decimal("0")

    def test_open_account_unknown_customer_raises_error(self):
        bank = Bank("B")
        with pytest.raises(CustomerNotFoundError):
            bank.open_account("no-such-id", VALID_ACCOUNT_ID)

    def test_open_account_without_kyc_raises_permission_error(self):
        bank = Bank("B")
        cid = bank.register_customer("Bob", VALID_EMAIL, VALID_PHONE)
        with pytest.raises(PermissionError, match="KYC"):
            bank.open_account(cid, VALID_ACCOUNT_ID)

    def test_open_account_invalid_id_raises_value_error(self):
        bank, cid = _bank_with_kyc_customer()
        with pytest.raises(ValueError, match="Invalid account ID"):
            bank.open_account(cid, "BAD")

    def test_open_account_duplicate_raises_error(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, VALID_ACCOUNT_ID)
        with pytest.raises(DuplicateAccountError):
            bank.open_account(cid, VALID_ACCOUNT_ID)


# ---------------------------------------------------------------------------
# close_account
# ---------------------------------------------------------------------------

class TestCloseAccount:

    def test_close_account_with_zero_balance(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, VALID_ACCOUNT_ID)
        bank.close_account(VALID_ACCOUNT_ID)
        assert VALID_ACCOUNT_ID not in bank.accounts

    def test_close_account_not_found_raises_error(self):
        bank = Bank("B")
        with pytest.raises(CustomerNotFoundError):
            bank.close_account("NONEXISTENT1")

    def test_close_account_nonzero_balance_raises_permission_error(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, VALID_ACCOUNT_ID, Decimal("100"))
        with pytest.raises(PermissionError, match="zero balance"):
            bank.close_account(VALID_ACCOUNT_ID)


# ---------------------------------------------------------------------------
# get_account
# ---------------------------------------------------------------------------

class TestGetAccount:

    def test_get_account_returns_correct_account(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, VALID_ACCOUNT_ID)
        acc = bank.get_account(VALID_ACCOUNT_ID)
        assert acc.account_id == VALID_ACCOUNT_ID

    def test_get_account_not_found_raises_error(self):
        bank = Bank("B")
        with pytest.raises(CustomerNotFoundError):
            bank.get_account("NONEXISTENT1")


# ---------------------------------------------------------------------------
# total_deposits
# ---------------------------------------------------------------------------

class TestTotalDeposits:

    def test_total_deposits_single_account(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, VALID_ACCOUNT_ID, Decimal("200"))
        assert bank.total_deposits() == Decimal("200")

    def test_total_deposits_multiple_accounts(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        bank.open_account(cid, "ACC7654321AB", Decimal("300"))
        assert bank.total_deposits() == Decimal("400")

    def test_total_deposits_no_accounts(self):
        bank = Bank("B")
        assert bank.total_deposits() == Decimal("0")


# ---------------------------------------------------------------------------
# find_accounts_by_owner
# ---------------------------------------------------------------------------

class TestFindAccountsByOwner:

    def test_find_existing_owner(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, VALID_ACCOUNT_ID)
        results = bank.find_accounts_by_owner("Alice")
        assert len(results) == 1

    def test_find_case_insensitive(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, VALID_ACCOUNT_ID)
        results = bank.find_accounts_by_owner("alice")
        assert len(results) == 1

    def test_find_no_match(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, VALID_ACCOUNT_ID)
        results = bank.find_accounts_by_owner("Nobody")
        assert results == []

    def test_find_empty_name_returns_empty(self):
        bank = Bank("B")
        assert bank.find_accounts_by_owner("") == []

    def test_find_multiple_accounts_same_owner(self):
        bank, cid = _bank_with_kyc_customer()
        bank.open_account(cid, "ACC1234567", Decimal("100"))
        bank.open_account(cid, "ACC7654321AB", Decimal("200"))
        results = bank.find_accounts_by_owner("Alice")
        assert len(results) == 2
