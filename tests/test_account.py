"""Comprehensive tests for src/account.py."""
import pytest
from decimal import Decimal
from src.account import Account, InsufficientFundsError, InvalidAmountError


# ---------------------------------------------------------------------------
# Account construction
# ---------------------------------------------------------------------------

class TestAccountInit:

    def test_create_account_with_defaults(self):
        acc = Account("ACC1234567", "Alice")
        assert acc.balance == Decimal("0")
        assert acc.owner_name == "Alice"
        assert acc.account_id == "ACC1234567"
        assert acc.is_frozen is False
        assert acc.transactions == []

    def test_create_account_with_initial_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        assert acc.balance == Decimal("100")

    def test_create_account_with_integer_balance(self):
        acc = Account("ACC1234567", "Alice", 500)
        assert acc.balance == Decimal("500")

    def test_create_account_records_created_at(self):
        acc = Account("ACC1234567", "Alice")
        assert acc.created_at is not None

    def test_create_account_empty_account_id_raises(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account("", "Alice")

    def test_create_account_none_account_id_raises(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(None, "Alice")

    def test_create_account_numeric_account_id_raises(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(12345, "Alice")

    def test_create_account_empty_owner_name_raises(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", "")

    def test_create_account_none_owner_name_raises(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", None)

    def test_create_account_numeric_owner_name_raises(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", 42)

    def test_create_account_negative_balance_raises(self):
        with pytest.raises(InvalidAmountError, match="Initial balance cannot be negative"):
            Account("ACC1234567", "Alice", Decimal("-1"))


# ---------------------------------------------------------------------------
# Deposit
# ---------------------------------------------------------------------------

class TestDeposit:

    def test_deposit_increases_balance(self):
        acc = Account("ACC1234567", "Alice")
        result = acc.deposit(Decimal("50"))
        assert result == Decimal("50")
        assert acc.balance == Decimal("50")

    def test_deposit_multiple_times(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        acc.deposit(Decimal("200"))
        assert acc.balance == Decimal("300")

    def test_deposit_with_integer_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(100)
        assert acc.balance == Decimal("100")

    def test_deposit_with_string_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit("75.50")
        assert acc.balance == Decimal("75.50")

    def test_deposit_records_transaction(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        assert len(acc.transactions) == 1
        assert acc.transactions[0]["type"] == "deposit"
        assert acc.transactions[0]["amount"] == Decimal("100")
        assert acc.transactions[0]["balance_after"] == Decimal("100")

    def test_deposit_zero_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(InvalidAmountError, match="Deposit amount must be positive"):
            acc.deposit(0)

    def test_deposit_negative_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(InvalidAmountError, match="Deposit amount must be positive"):
            acc.deposit(Decimal("-50"))

    def test_deposit_to_frozen_account_raises_permission_error(self):
        acc = Account("ACC1234567", "Alice")
        acc.freeze()
        with pytest.raises(PermissionError, match="Cannot deposit to a frozen account"):
            acc.deposit(Decimal("100"))

    def test_deposit_very_large_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("999999999999.99"))
        assert acc.balance == Decimal("999999999999.99")


# ---------------------------------------------------------------------------
# Withdraw
# ---------------------------------------------------------------------------

class TestWithdraw:

    def test_withdraw_decreases_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        result = acc.withdraw(Decimal("30"))
        assert result == Decimal("70")
        assert acc.balance == Decimal("70")

    def test_withdraw_exact_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        result = acc.withdraw(Decimal("100"))
        assert result == Decimal("0")

    def test_withdraw_records_transaction(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(Decimal("30"))
        assert len(acc.transactions) == 1
        assert acc.transactions[0]["type"] == "withdraw"
        assert acc.transactions[0]["amount"] == Decimal("30")
        assert acc.transactions[0]["balance_after"] == Decimal("70")

    def test_withdraw_zero_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InvalidAmountError, match="Withdrawal amount must be positive"):
            acc.withdraw(0)

    def test_withdraw_negative_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InvalidAmountError, match="Withdrawal amount must be positive"):
            acc.withdraw(Decimal("-10"))

    def test_withdraw_exceeds_balance_raises_insufficient_funds(self):
        acc = Account("ACC1234567", "Alice", Decimal("50"))
        with pytest.raises(InsufficientFundsError, match="Cannot withdraw"):
            acc.withdraw(Decimal("100"))

    def test_withdraw_from_frozen_account_raises_permission_error(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        with pytest.raises(PermissionError, match="Cannot withdraw from a frozen account"):
            acc.withdraw(Decimal("10"))

    def test_withdraw_with_string_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw("25")
        assert acc.balance == Decimal("75")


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
        acc.deposit(Decimal("200"))
        history = acc.get_transaction_history()
        assert history[0]["amount"] == Decimal("200")
        assert history[1]["amount"] == Decimal("100")

    def test_history_with_limit(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("10"))
        acc.deposit(Decimal("20"))
        acc.deposit(Decimal("30"))
        history = acc.get_transaction_history(limit=2)
        assert len(history) == 2
        assert history[0]["amount"] == Decimal("30")

    def test_history_with_limit_zero(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        history = acc.get_transaction_history(limit=0)
        assert history == []

    def test_history_with_negative_limit_raises(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(ValueError, match="limit must be non-negative"):
            acc.get_transaction_history(limit=-1)

    def test_history_limit_exceeds_total_returns_all(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("10"))
        history = acc.get_transaction_history(limit=100)
        assert len(history) == 1
