"""Comprehensive tests for Account model and operations."""
import pytest
from decimal import Decimal
from src.account import Account, InsufficientFundsError, InvalidAmountError


# ---------------------------------------------------------------------------
# Original baseline tests (kept intact)
# ---------------------------------------------------------------------------

def test_create_account():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    assert acc.balance == Decimal("100")
    assert acc.owner_name == "Alice"


def test_deposit_increases_balance():
    acc = Account("ACC1234567", "Alice")
    acc.deposit(Decimal("50"))
    assert acc.balance == Decimal("50")


def test_withdraw_decreases_balance():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    acc.withdraw(Decimal("30"))
    assert acc.balance == Decimal("70")


# ---------------------------------------------------------------------------
# Account construction — error paths
# ---------------------------------------------------------------------------

class TestAccountInit:

    def test_empty_account_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id"):
            Account("", "Alice")

    def test_none_account_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id"):
            Account(None, "Alice")

    def test_non_string_account_id_raises_value_error(self):
        with pytest.raises(ValueError, match="account_id"):
            Account(12345, "Alice")

    def test_empty_owner_name_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name"):
            Account("ACC1234567", "")

    def test_none_owner_name_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name"):
            Account("ACC1234567", None)

    def test_non_string_owner_name_raises_value_error(self):
        with pytest.raises(ValueError, match="owner_name"):
            Account("ACC1234567", 12345)

    def test_negative_initial_balance_raises_invalid_amount(self):
        with pytest.raises(InvalidAmountError, match="negative"):
            Account("ACC1234567", "Alice", Decimal("-1"))

    def test_zero_initial_balance_is_allowed(self):
        acc = Account("ACC1234567", "Alice", Decimal("0"))
        assert acc.balance == Decimal("0")

    def test_large_initial_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("99999999.99"))
        assert acc.balance == Decimal("99999999.99")

    def test_string_initial_balance_converted(self):
        acc = Account("ACC1234567", "Alice", "100")
        assert acc.balance == Decimal("100")


# ---------------------------------------------------------------------------
# deposit — error paths and edge cases
# ---------------------------------------------------------------------------

class TestDeposit:

    def test_deposit_zero_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(InvalidAmountError, match="positive"):
            acc.deposit(Decimal("0"))

    def test_deposit_negative_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(InvalidAmountError, match="positive"):
            acc.deposit(Decimal("-10"))

    def test_deposit_to_frozen_account_raises_permission_error(self):
        acc = Account("ACC1234567", "Alice")
        acc.freeze()
        with pytest.raises(PermissionError, match="frozen"):
            acc.deposit(Decimal("100"))

    def test_deposit_records_transaction(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("75"))
        assert len(acc.transactions) == 1
        assert acc.transactions[0]["type"] == "deposit"
        assert acc.transactions[0]["amount"] == Decimal("75")
        assert acc.transactions[0]["balance_after"] == Decimal("75")

    def test_deposit_string_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit("50")
        assert acc.balance == Decimal("50")

    def test_deposit_very_large_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("99999999.99"))
        assert acc.balance == Decimal("99999999.99")


# ---------------------------------------------------------------------------
# withdraw — error paths and edge cases
# ---------------------------------------------------------------------------

class TestWithdraw:

    def test_withdraw_zero_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InvalidAmountError, match="positive"):
            acc.withdraw(Decimal("0"))

    def test_withdraw_negative_raises_invalid_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InvalidAmountError, match="positive"):
            acc.withdraw(Decimal("-10"))

    def test_withdraw_from_frozen_account_raises_permission_error(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        with pytest.raises(PermissionError, match="frozen"):
            acc.withdraw(Decimal("50"))

    def test_withdraw_exceeding_balance_raises_insufficient_funds(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InsufficientFundsError, match="balance"):
            acc.withdraw(Decimal("200"))

    def test_withdraw_exact_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(Decimal("100"))
        assert acc.balance == Decimal("0")

    def test_withdraw_records_transaction(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(Decimal("30"))
        assert len(acc.transactions) == 1
        assert acc.transactions[0]["type"] == "withdraw"
        assert acc.transactions[0]["amount"] == Decimal("30")
        assert acc.transactions[0]["balance_after"] == Decimal("70")

    def test_withdraw_string_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw("30")
        assert acc.balance == Decimal("70")


# ---------------------------------------------------------------------------
# freeze / unfreeze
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
# get_transaction_history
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
        assert len(history) == 2
        assert history[0]["amount"] == Decimal("200")
        assert history[1]["amount"] == Decimal("100")

    def test_history_with_limit(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        acc.deposit(Decimal("200"))
        acc.deposit(Decimal("300"))
        history = acc.get_transaction_history(limit=2)
        assert len(history) == 2
        assert history[0]["amount"] == Decimal("300")

    def test_history_limit_zero_returns_empty(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        assert acc.get_transaction_history(limit=0) == []

    def test_history_negative_limit_raises_value_error(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(ValueError, match="non-negative"):
            acc.get_transaction_history(limit=-1)

    def test_history_limit_exceeds_count(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        history = acc.get_transaction_history(limit=10)
        assert len(history) == 1
