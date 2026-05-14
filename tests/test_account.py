"""Comprehensive tests for Account model and operations."""
from datetime import datetime
from decimal import Decimal

import pytest

from src.account import Account, InsufficientFundsError, InvalidAmountError


# ---------------------------------------------------------------------------
# Construction – happy path
# ---------------------------------------------------------------------------

class TestAccountCreation:

    def test_create_account_with_defaults(self):
        acc = Account("ACC1234567", "Alice")
        assert acc.account_id == "ACC1234567"
        assert acc.owner_name == "Alice"
        assert acc.balance == Decimal("0")
        assert acc.is_frozen is False
        assert acc.transactions == []
        assert isinstance(acc.created_at, datetime)

    def test_create_account_with_initial_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        assert acc.balance == Decimal("100")

    def test_create_account_with_integer_balance(self):
        acc = Account("ACC1234567", "Alice", 500)
        assert acc.balance == Decimal("500")

    def test_create_account_with_zero_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("0"))
        assert acc.balance == Decimal("0")

    def test_create_account_with_very_large_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("99999999999.99"))
        assert acc.balance == Decimal("99999999999.99")


# ---------------------------------------------------------------------------
# Construction – error paths
# ---------------------------------------------------------------------------

class TestAccountCreationErrors:

    def test_create_account_empty_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account("", "Alice")

    def test_create_account_none_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(None, "Alice")

    def test_create_account_non_string_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(123, "Alice")

    def test_create_account_empty_owner_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", "")

    def test_create_account_none_owner_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", None)

    def test_create_account_non_string_owner_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", 42)

    def test_create_account_negative_balance_raises_invalid_amount(self):
        with pytest.raises(InvalidAmountError, match="Initial balance cannot be negative"):
            Account("ACC1234567", "Alice", Decimal("-1"))


# ---------------------------------------------------------------------------
# Deposit – happy path
# ---------------------------------------------------------------------------

class TestDeposit:

    def test_deposit_increases_balance(self):
        acc = Account("ACC1234567", "Alice")
        result = acc.deposit(Decimal("50"))
        assert acc.balance == Decimal("50")
        assert result == Decimal("50")

    def test_deposit_returns_new_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        result = acc.deposit(Decimal("25.50"))
        assert result == Decimal("125.50")

    def test_deposit_records_transaction(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("50"))
        assert len(acc.transactions) == 1
        tx = acc.transactions[0]
        assert tx["type"] == "deposit"
        assert tx["amount"] == Decimal("50")
        assert tx["balance_after"] == Decimal("50")
        assert isinstance(tx["timestamp"], datetime)

    def test_deposit_integer_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(100)
        assert acc.balance == Decimal("100")

    def test_deposit_string_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit("75.25")
        assert acc.balance == Decimal("75.25")

    def test_multiple_deposits_accumulate(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("10"))
        acc.deposit(Decimal("20"))
        acc.deposit(Decimal("30"))
        assert acc.balance == Decimal("60")
        assert len(acc.transactions) == 3

    def test_deposit_very_large_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("999999999999.99"))
        assert acc.balance == Decimal("999999999999.99")


# ---------------------------------------------------------------------------
# Deposit – error paths
# ---------------------------------------------------------------------------

class TestDepositErrors:

    def test_deposit_zero_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(InvalidAmountError, match="Deposit amount must be positive"):
            acc.deposit(Decimal("0"))

    def test_deposit_negative_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(InvalidAmountError, match="Deposit amount must be positive"):
            acc.deposit(Decimal("-10"))

    def test_deposit_to_frozen_account_raises_permission_error(self):
        acc = Account("ACC1234567", "Alice")
        acc.freeze()
        with pytest.raises(PermissionError, match="Cannot deposit to a frozen account"):
            acc.deposit(Decimal("50"))


# ---------------------------------------------------------------------------
# Withdraw – happy path
# ---------------------------------------------------------------------------

class TestWithdraw:

    def test_withdraw_decreases_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        result = acc.withdraw(Decimal("30"))
        assert acc.balance == Decimal("70")
        assert result == Decimal("70")

    def test_withdraw_exact_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        result = acc.withdraw(Decimal("100"))
        assert acc.balance == Decimal("0")
        assert result == Decimal("0")

    def test_withdraw_records_transaction(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(Decimal("30"))
        assert len(acc.transactions) == 1
        tx = acc.transactions[0]
        assert tx["type"] == "withdraw"
        assert tx["amount"] == Decimal("30")
        assert tx["balance_after"] == Decimal("70")

    def test_withdraw_integer_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(50)
        assert acc.balance == Decimal("50")

    def test_withdraw_string_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw("25.50")
        assert acc.balance == Decimal("74.50")


# ---------------------------------------------------------------------------
# Withdraw – error paths
# ---------------------------------------------------------------------------

class TestWithdrawErrors:

    def test_withdraw_zero_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InvalidAmountError, match="Withdrawal amount must be positive"):
            acc.withdraw(Decimal("0"))

    def test_withdraw_negative_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InvalidAmountError, match="Withdrawal amount must be positive"):
            acc.withdraw(Decimal("-5"))

    def test_withdraw_from_frozen_account_raises_permission_error(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        with pytest.raises(PermissionError, match="Cannot withdraw from a frozen account"):
            acc.withdraw(Decimal("10"))

    def test_withdraw_exceeds_balance_raises_insufficient_funds(self):
        acc = Account("ACC1234567", "Alice", Decimal("50"))
        with pytest.raises(InsufficientFundsError, match="Cannot withdraw 100"):
            acc.withdraw(Decimal("100"))

    def test_withdraw_from_zero_balance_raises_insufficient_funds(self):
        acc = Account("ACC1234567", "Alice", Decimal("0"))
        with pytest.raises(InsufficientFundsError):
            acc.withdraw(Decimal("1"))


# ---------------------------------------------------------------------------
# Freeze / Unfreeze
# ---------------------------------------------------------------------------

class TestFreezeUnfreeze:

    def test_freeze_sets_flag(self):
        acc = Account("ACC1234567", "Alice")
        acc.freeze()
        assert acc.is_frozen is True

    def test_unfreeze_clears_flag(self):
        acc = Account("ACC1234567", "Alice")
        acc.freeze()
        acc.unfreeze()
        assert acc.is_frozen is False

    def test_operations_work_after_unfreeze(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        acc.unfreeze()
        acc.deposit(Decimal("50"))
        assert acc.balance == Decimal("150")
        acc.withdraw(Decimal("30"))
        assert acc.balance == Decimal("120")

    def test_double_freeze_is_idempotent(self):
        acc = Account("ACC1234567", "Alice")
        acc.freeze()
        acc.freeze()
        assert acc.is_frozen is True

    def test_double_unfreeze_is_idempotent(self):
        acc = Account("ACC1234567", "Alice")
        acc.unfreeze()
        assert acc.is_frozen is False


# ---------------------------------------------------------------------------
# Transaction History
# ---------------------------------------------------------------------------

class TestTransactionHistory:

    def test_history_empty_on_new_account(self):
        acc = Account("ACC1234567", "Alice")
        assert acc.get_transaction_history() == []

    def test_history_returns_most_recent_first(self):
        acc = Account("ACC1234567", "Alice", Decimal("1000"))
        acc.deposit(Decimal("10"))
        acc.withdraw(Decimal("5"))
        acc.deposit(Decimal("20"))
        history = acc.get_transaction_history()
        assert len(history) == 3
        assert history[0]["type"] == "deposit"
        assert history[0]["amount"] == Decimal("20")
        assert history[1]["type"] == "withdraw"
        assert history[2]["type"] == "deposit"

    def test_history_limit_returns_n_most_recent(self):
        acc = Account("ACC1234567", "Alice", Decimal("1000"))
        acc.deposit(Decimal("10"))
        acc.deposit(Decimal("20"))
        acc.deposit(Decimal("30"))
        history = acc.get_transaction_history(limit=2)
        assert len(history) == 2
        assert history[0]["amount"] == Decimal("30")
        assert history[1]["amount"] == Decimal("20")

    def test_history_limit_zero_returns_empty(self):
        acc = Account("ACC1234567", "Alice", Decimal("1000"))
        acc.deposit(Decimal("10"))
        assert acc.get_transaction_history(limit=0) == []

    def test_history_limit_exceeds_length_returns_all(self):
        acc = Account("ACC1234567", "Alice", Decimal("1000"))
        acc.deposit(Decimal("10"))
        history = acc.get_transaction_history(limit=100)
        assert len(history) == 1

    def test_history_negative_limit_raises_value_error(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(ValueError, match="limit must be non-negative"):
            acc.get_transaction_history(limit=-1)
