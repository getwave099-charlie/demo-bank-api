"""Comprehensive tests for Account model and operations."""
from decimal import Decimal
import pytest
from src.account import Account, InsufficientFundsError, InvalidAmountError


# ─── Construction ──────────────────────────────────────────────────────────────

class TestAccountCreation:
    """Verify account initialization and validation rules."""

    def test_create_account_with_default_balance(self):
        acc = Account("ACC1234567", "Alice")
        assert acc.balance == Decimal("0")
        assert acc.owner_name == "Alice"
        assert acc.account_id == "ACC1234567"
        assert acc.is_frozen is False
        assert acc.transactions == []

    def test_create_account_with_initial_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        assert acc.balance == Decimal("100")

    def test_create_account_with_large_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("999999999.99"))
        assert acc.balance == Decimal("999999999.99")

    def test_create_account_with_zero_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("0"))
        assert acc.balance == Decimal("0")

    def test_create_account_raises_on_empty_account_id(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account("", "Alice")

    def test_create_account_raises_on_none_account_id(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(None, "Alice")

    def test_create_account_raises_on_non_string_account_id(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(12345, "Alice")

    def test_create_account_raises_on_empty_owner_name(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", "")

    def test_create_account_raises_on_none_owner_name(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", None)

    def test_create_account_raises_on_non_string_owner_name(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", 123)

    def test_create_account_raises_on_negative_initial_balance(self):
        with pytest.raises(InvalidAmountError, match="Initial balance cannot be negative"):
            Account("ACC1234567", "Alice", Decimal("-1"))


# ─── Deposit ───────────────────────────────────────────────────────────────────

class TestDeposit:
    """Verify deposit behavior including edge cases."""

    def test_deposit_increases_balance(self):
        acc = Account("ACC1234567", "Alice")
        result = acc.deposit(Decimal("50"))
        assert acc.balance == Decimal("50")
        assert result == Decimal("50")

    def test_deposit_records_transaction(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        assert len(acc.transactions) == 1
        tx = acc.transactions[0]
        assert tx["type"] == "deposit"
        assert tx["amount"] == Decimal("100")
        assert tx["balance_after"] == Decimal("100")

    def test_deposit_small_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("0.01"))
        assert acc.balance == Decimal("0.01")

    def test_deposit_large_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("999999999.99"))
        assert acc.balance == Decimal("999999999.99")

    def test_deposit_raises_on_zero(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(InvalidAmountError, match="Deposit amount must be positive"):
            acc.deposit(Decimal("0"))

    def test_deposit_raises_on_negative(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(InvalidAmountError, match="Deposit amount must be positive"):
            acc.deposit(Decimal("-10"))

    def test_deposit_raises_on_frozen_account(self):
        acc = Account("ACC1234567", "Alice")
        acc.freeze()
        with pytest.raises(PermissionError, match="Cannot deposit to a frozen account"):
            acc.deposit(Decimal("50"))

    def test_deposit_with_integer_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(100)
        assert acc.balance == Decimal("100")

    def test_deposit_with_string_amount(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit("75.50")
        assert acc.balance == Decimal("75.50")


# ─── Withdrawal ────────────────────────────────────────────────────────────────

class TestWithdraw:
    """Verify withdrawal behavior including error paths."""

    def test_withdraw_decreases_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        result = acc.withdraw(Decimal("30"))
        assert acc.balance == Decimal("70")
        assert result == Decimal("70")

    def test_withdraw_records_transaction(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(Decimal("30"))
        assert len(acc.transactions) == 1
        tx = acc.transactions[0]
        assert tx["type"] == "withdraw"
        assert tx["amount"] == Decimal("30")
        assert tx["balance_after"] == Decimal("70")

    def test_withdraw_exact_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(Decimal("100"))
        assert acc.balance == Decimal("0")

    def test_withdraw_raises_insufficient_funds_when_amount_exceeds_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("50"))
        with pytest.raises(InsufficientFundsError, match="Cannot withdraw"):
            acc.withdraw(Decimal("51"))

    def test_withdraw_raises_on_zero(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InvalidAmountError, match="Withdrawal amount must be positive"):
            acc.withdraw(Decimal("0"))

    def test_withdraw_raises_on_negative(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(InvalidAmountError, match="Withdrawal amount must be positive"):
            acc.withdraw(Decimal("-10"))

    def test_withdraw_raises_on_frozen_account(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        with pytest.raises(PermissionError, match="Cannot withdraw from a frozen account"):
            acc.withdraw(Decimal("30"))

    def test_withdraw_small_amount(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(Decimal("0.01"))
        assert acc.balance == Decimal("99.99")


# ─── Freeze / Unfreeze ─────────────────────────────────────────────────────────

class TestFreezeUnfreeze:
    """Verify account freeze and unfreeze operations."""

    def test_freeze_blocks_deposits(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        assert acc.is_frozen is True
        with pytest.raises(PermissionError):
            acc.deposit(Decimal("10"))

    def test_freeze_blocks_withdrawals(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        with pytest.raises(PermissionError):
            acc.withdraw(Decimal("10"))

    def test_unfreeze_allows_deposits(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        acc.unfreeze()
        assert acc.is_frozen is False
        acc.deposit(Decimal("10"))
        assert acc.balance == Decimal("110")

    def test_unfreeze_allows_withdrawals(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        acc.unfreeze()
        acc.withdraw(Decimal("10"))
        assert acc.balance == Decimal("90")


# ─── Transaction History ───────────────────────────────────────────────────────

class TestTransactionHistory:
    """Verify transaction history retrieval with limit."""

    def test_get_transaction_history_returns_all(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.deposit(Decimal("10"))
        acc.withdraw(Decimal("5"))
        history = acc.get_transaction_history()
        assert len(history) == 2
        # Most recent first
        assert history[0]["type"] == "withdraw"
        assert history[1]["type"] == "deposit"

    def test_get_transaction_history_with_limit(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.deposit(Decimal("10"))
        acc.deposit(Decimal("20"))
        acc.deposit(Decimal("30"))
        history = acc.get_transaction_history(limit=2)
        assert len(history) == 2
        assert history[0]["amount"] == Decimal("30")

    def test_get_transaction_history_with_limit_zero(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.deposit(Decimal("10"))
        history = acc.get_transaction_history(limit=0)
        assert history == []

    def test_get_transaction_history_with_negative_limit_raises(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        with pytest.raises(ValueError, match="limit must be non-negative"):
            acc.get_transaction_history(limit=-1)

    def test_get_transaction_history_empty(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        history = acc.get_transaction_history()
        assert history == []

    def test_get_transaction_history_limit_exceeds_count(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.deposit(Decimal("10"))
        history = acc.get_transaction_history(limit=50)
        assert len(history) == 1
