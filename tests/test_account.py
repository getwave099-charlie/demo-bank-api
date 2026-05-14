"""Comprehensive tests for Account model and operations."""
import pytest
from decimal import Decimal
from src.account import Account, InsufficientFundsError, InvalidAmountError


# ── Construction ──────────────────────────────────────────────────────────────

class TestAccountCreation:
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

    def test_create_account_with_zero_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("0"))
        assert acc.balance == Decimal("0")

    def test_create_account_rejects_empty_account_id(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account("", "Alice")

    def test_create_account_rejects_none_account_id(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(None, "Alice")

    def test_create_account_rejects_non_string_account_id(self):
        with pytest.raises(ValueError, match="account_id must be a non-empty string"):
            Account(12345, "Alice")

    def test_create_account_rejects_empty_owner_name(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", "")

    def test_create_account_rejects_none_owner_name(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", None)

    def test_create_account_rejects_non_string_owner_name(self):
        with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
            Account("ACC1234567", 42)

    def test_create_account_rejects_negative_initial_balance(self):
        with pytest.raises(InvalidAmountError, match="Initial balance cannot be negative"):
            Account("ACC1234567", "Alice", Decimal("-1"))

    def test_create_account_with_very_large_initial_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("999999999999.99"))
        assert acc.balance == Decimal("999999999999.99")

    def test_create_account_sets_created_at(self):
        acc = Account("ACC1234567", "Alice")
        assert acc.created_at is not None


# ── Deposits ──────────────────────────────────────────────────────────────────

class TestDeposit:
    def test_deposit_increases_balance(self):
        acc = Account("ACC1234567", "Alice")
        result = acc.deposit(Decimal("50"))
        assert result == Decimal("50")
        assert acc.balance == Decimal("50")

    def test_deposit_records_transaction(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("100"))
        assert len(acc.transactions) == 1
        tx = acc.transactions[0]
        assert tx["type"] == "deposit"
        assert tx["amount"] == Decimal("100")
        assert tx["balance_after"] == Decimal("100")
        assert "timestamp" in tx

    def test_deposit_multiple_times_accumulates(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("50"))
        acc.deposit(Decimal("25.50"))
        assert acc.balance == Decimal("75.50")
        assert len(acc.transactions) == 2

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

    def test_deposit_with_very_large_amount(self):
        acc = Account("ACC1234567", "Alice")
        large = Decimal("9999999999999.99")
        acc.deposit(large)
        assert acc.balance == large

    def test_deposit_accepts_int_input(self):
        acc = Account("ACC1234567", "Alice")
        result = acc.deposit(100)
        assert result == Decimal("100")

    def test_deposit_accepts_string_input(self):
        acc = Account("ACC1234567", "Alice")
        result = acc.deposit("75.25")
        assert result == Decimal("75.25")


# ── Withdrawals ───────────────────────────────────────────────────────────────

class TestWithdraw:
    def test_withdraw_decreases_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        result = acc.withdraw(Decimal("30"))
        assert result == Decimal("70")
        assert acc.balance == Decimal("70")

    def test_withdraw_records_transaction(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.withdraw(Decimal("40"))
        assert len(acc.transactions) == 1
        tx = acc.transactions[0]
        assert tx["type"] == "withdraw"
        assert tx["amount"] == Decimal("40")
        assert tx["balance_after"] == Decimal("60")

    def test_withdraw_entire_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        result = acc.withdraw(Decimal("100"))
        assert result == Decimal("0")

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

    def test_withdraw_raises_insufficient_funds_when_amount_exceeds_balance(self):
        acc = Account("ACC1234567", "Alice", Decimal("50"))
        with pytest.raises(InsufficientFundsError, match="Cannot withdraw 100"):
            acc.withdraw(Decimal("100"))

    def test_withdraw_exact_penny_over_balance_raises_insufficient_funds(self):
        acc = Account("ACC1234567", "Alice", Decimal("100.00"))
        with pytest.raises(InsufficientFundsError):
            acc.withdraw(Decimal("100.01"))

    def test_withdraw_accepts_int_input(self):
        acc = Account("ACC1234567", "Alice", Decimal("200"))
        result = acc.withdraw(50)
        assert result == Decimal("150")


# ── Freeze / Unfreeze ────────────────────────────────────────────────────────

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

    def test_unfreeze_allows_deposit_after_freeze(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        acc.unfreeze()
        acc.deposit(Decimal("50"))
        assert acc.balance == Decimal("150")

    def test_unfreeze_allows_withdraw_after_freeze(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.freeze()
        acc.unfreeze()
        acc.withdraw(Decimal("20"))
        assert acc.balance == Decimal("80")

    def test_double_freeze_is_idempotent(self):
        acc = Account("ACC1234567", "Alice")
        acc.freeze()
        acc.freeze()
        assert acc.is_frozen is True


# ── Transaction History ───────────────────────────────────────────────────────

class TestTransactionHistory:
    def test_get_transaction_history_empty(self):
        acc = Account("ACC1234567", "Alice")
        assert acc.get_transaction_history() == []

    def test_get_transaction_history_returns_most_recent_first(self):
        acc = Account("ACC1234567", "Alice", Decimal("500"))
        acc.deposit(Decimal("100"))
        acc.withdraw(Decimal("50"))
        history = acc.get_transaction_history()
        assert len(history) == 2
        assert history[0]["type"] == "withdraw"
        assert history[1]["type"] == "deposit"

    def test_get_transaction_history_with_limit(self):
        acc = Account("ACC1234567", "Alice", Decimal("500"))
        acc.deposit(Decimal("10"))
        acc.deposit(Decimal("20"))
        acc.deposit(Decimal("30"))
        history = acc.get_transaction_history(limit=2)
        assert len(history) == 2
        assert history[0]["amount"] == Decimal("30")
        assert history[1]["amount"] == Decimal("20")

    def test_get_transaction_history_with_zero_limit(self):
        acc = Account("ACC1234567", "Alice", Decimal("100"))
        acc.deposit(Decimal("50"))
        assert acc.get_transaction_history(limit=0) == []

    def test_get_transaction_history_limit_exceeds_count(self):
        acc = Account("ACC1234567", "Alice")
        acc.deposit(Decimal("10"))
        history = acc.get_transaction_history(limit=100)
        assert len(history) == 1

    def test_get_transaction_history_negative_limit_raises(self):
        acc = Account("ACC1234567", "Alice")
        with pytest.raises(ValueError, match="limit must be non-negative"):
            acc.get_transaction_history(limit=-1)
