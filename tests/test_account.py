"""Comprehensive tests for Account model and operations."""
from datetime import datetime
from decimal import Decimal, InvalidOperation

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
        acc = Account("ACC1234567", "Alice", Decimal("500.50"))
        assert acc.balance == Decimal("500.50")

    def test_create_account_with_zero_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("0"))
        assert acc.balance == Decimal("0")

    def test_create_account_with_int_balance(self):
        acc = Account("ACC1234567", "Alice", 100)
        assert acc.balance == Decimal("100")

    def test_create_account_with_very_large_balance(self):
        large = Decimal("999999999999.99")
        acc = Account("ACC1234567", "Alice", large)
        assert acc.balance == large


# ---------------------------------------------------------------------------
# Construction – error paths
# ---------------------------------------------------------------------------

class TestAccountCreationErrors:

    def test_empty_account_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account("", "Alice")

    def test_none_account_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(None, "Alice")

    def test_non_string_account_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(12345, "Alice")

    def test_empty_owner_name_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", "")

    def test_none_owner_name_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", None)

    def test_non_string_owner_name_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", 42)

    def test_negative_initial_balance_raises_invalid_amount(self):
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

    def test_multiple_deposits_accumulate(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        acc.deposit(Decimal("200"))
        assert acc.balance == Decimal("300")

    def test_deposit_records_transaction(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("75"))
        assert len(acc.transactions) == 1
        txn = acc.transactions[0]
        assert txn["type"] == "deposit"
        assert txn["amount"] == Decimal("75")
        assert txn["balance_after"] == Decimal("75")
        assert isinstance(txn["timestamp"], datetime)

    def test_deposit_with_int_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(50)
        assert acc.balance == Decimal("50")

    def test_deposit_with_string_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit("100.25")
        assert acc.balance == Decimal("100.25")

    def test_deposit_very_large_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("999999999999.99"))
        assert acc.balance == Decimal("999999999999.99")

    def test_deposit_small_fractional_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("0.01"))
        assert acc.balance == Decimal("0.01")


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
        acc = Account("ACC1234567", "Alice", Decimal("100"))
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
        acc = Account("ACC1234567", "Alice", Decimal("200"))
        acc.withdraw(Decimal("50"))
        txn = acc.transactions[0]
        assert txn["type"] == "withdraw"
        assert txn["amount"] == Decimal("50")
        assert txn["balance_after"] == Decimal("150")

    def test_withdraw_with_int_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(50)
        assert acc.balance == Decimal("50")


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

    def test_withdraw_exceeding_balance_raises_insufficient_funds(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InsufficientFundsError, match="Cannot withdraw 200"):
            acc.withdraw(Decimal("200"))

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
        acc.withdraw(Decimal("25"))
        assert acc.balance == Decimal("125")


# ---------------------------------------------------------------------------
# Transaction history
# ---------------------------------------------------------------------------

class TestTransactionHistory:

    def test_empty_history(self):
        acc = Account("ACC1234567", "Alice")
        assert acc.get_transaction_history() == []

    def test_history_returns_most_recent_first(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        acc.withdraw(Decimal("30"))
        acc.deposit(Decimal("50"))
        history = acc.get_transaction_history()
        assert len(history) == 3
        assert history[0]["type"] == "deposit"
        assert history[0]["amount"] == Decimal("50")
        assert history[2]["type"] == "deposit"
        assert history[2]["amount"] == Decimal("100")

    def test_history_with_limit(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        acc.deposit(Decimal("200"))
        acc.deposit(Decimal("300"))
        history = acc.get_transaction_history(limit=2)
        assert len(history) == 2
        assert history[0]["amount"] == Decimal("300")

    def test_history_with_limit_zero(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        assert acc.get_transaction_history(limit=0) == []

    def test_history_with_limit_exceeding_count(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        history = acc.get_transaction_history(limit=999)
        assert len(history) == 1

    def test_history_negative_limit_raises_value_error(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(ValueError, match="limit must be non-negative"):
            acc.get_transaction_history(limit=-1)
