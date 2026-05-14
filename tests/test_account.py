"""Comprehensive tests for Account model and operations."""
from decimal import Decimal
import pytest
from src.account import Account, InsufficientFundsError, InvalidAmountError


# ──────────────────────────────────────────────────────────
#  Construction – happy path
# ──────────────────────────────────────────────────────────

def test_create_account():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    assert acc.balance == Decimal("100")
    assert acc.owner_name == "Alice"


def test_create_account_default_balance():
    acc = Account("ACC1234567", "Alice")
    assert acc.balance == Decimal("0")
    assert acc.is_frozen is False
    assert acc.transactions == []
    assert acc.created_at is not None


# ──────────────────────────────────────────────────────────
#  Construction – error paths
# ──────────────────────────────────────────────────────────

def test_create_account_with_empty_id_raises_value_error():
    with pytest.raises(ValueError, match="account_id must be a non-empty string"):
        Account("", "Alice")


def test_create_account_with_non_string_id_raises_value_error():
    with pytest.raises(ValueError, match="account_id must be a non-empty string"):
        Account(12345, "Alice")


def test_create_account_with_empty_owner_raises_value_error():
    with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
        Account("ACC1234567", "")


def test_create_account_with_non_string_owner_raises_value_error():
    with pytest.raises(ValueError, match="owner_name must be a non-empty string"):
        Account("ACC1234567", 999)


def test_create_account_with_negative_balance_raises_invalid_amount():
    with pytest.raises(InvalidAmountError, match="Initial balance cannot be negative"):
        Account("ACC1234567", "Alice", Decimal("-50"))


# ──────────────────────────────────────────────────────────
#  Deposit – happy path
# ──────────────────────────────────────────────────────────

def test_deposit_increases_balance():
    acc = Account("ACC1234567", "Alice")
    acc.deposit(Decimal("50"))
    assert acc.balance == Decimal("50")


def test_deposit_records_transaction():
    acc = Account("ACC1234567", "Alice")
    acc.deposit(Decimal("200"))
    assert len(acc.transactions) == 1
    txn = acc.transactions[0]
    assert txn["type"] == "deposit"
    assert txn["amount"] == Decimal("200")
    assert txn["balance_after"] == Decimal("200")


def test_deposit_with_integer_amount():
    acc = Account("ACC1234567", "Alice")
    result = acc.deposit(100)
    assert result == Decimal("100")


def test_deposit_very_large_amount():
    acc = Account("ACC1234567", "Alice")
    large = Decimal("999999999999.99")
    result = acc.deposit(large)
    assert result == large


# ──────────────────────────────────────────────────────────
#  Deposit – error paths
# ──────────────────────────────────────────────────────────

def test_deposit_zero_raises_invalid_amount():
    acc = Account("ACC1234567", "Alice")
    with pytest.raises(InvalidAmountError, match="Deposit amount must be positive"):
        acc.deposit(Decimal("0"))


def test_deposit_negative_raises_invalid_amount():
    acc = Account("ACC1234567", "Alice")
    with pytest.raises(InvalidAmountError, match="Deposit amount must be positive"):
        acc.deposit(Decimal("-10"))


def test_deposit_to_frozen_account_raises_permission_error():
    acc = Account("ACC1234567", "Alice")
    acc.freeze()
    with pytest.raises(PermissionError, match="Cannot deposit to a frozen account"):
        acc.deposit(Decimal("50"))


# ──────────────────────────────────────────────────────────
#  Withdraw – happy path
# ──────────────────────────────────────────────────────────

def test_withdraw_decreases_balance():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    acc.withdraw(Decimal("30"))
    assert acc.balance == Decimal("70")


def test_withdraw_exact_balance_leaves_zero():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    result = acc.withdraw(Decimal("100"))
    assert result == Decimal("0")


def test_withdraw_records_transaction():
    acc = Account("ACC1234567", "Alice", Decimal("500"))
    acc.withdraw(Decimal("150"))
    txn = acc.transactions[0]
    assert txn["type"] == "withdraw"
    assert txn["amount"] == Decimal("150")
    assert txn["balance_after"] == Decimal("350")


# ──────────────────────────────────────────────────────────
#  Withdraw – error paths
# ──────────────────────────────────────────────────────────

def test_withdraw_zero_raises_invalid_amount():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    with pytest.raises(InvalidAmountError, match="Withdrawal amount must be positive"):
        acc.withdraw(Decimal("0"))


def test_withdraw_negative_raises_invalid_amount():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    with pytest.raises(InvalidAmountError, match="Withdrawal amount must be positive"):
        acc.withdraw(Decimal("-5"))


def test_withdraw_from_frozen_account_raises_permission_error():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    acc.freeze()
    with pytest.raises(PermissionError, match="Cannot withdraw from a frozen account"):
        acc.withdraw(Decimal("10"))


def test_withdraw_exceeding_balance_raises_insufficient_funds():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    with pytest.raises(InsufficientFundsError, match="Cannot withdraw 200"):
        acc.withdraw(Decimal("200"))


# ──────────────────────────────────────────────────────────
#  Freeze / Unfreeze
# ──────────────────────────────────────────────────────────

def test_freeze_sets_flag():
    acc = Account("ACC1234567", "Alice")
    acc.freeze()
    assert acc.is_frozen is True


def test_unfreeze_clears_flag():
    acc = Account("ACC1234567", "Alice")
    acc.freeze()
    acc.unfreeze()
    assert acc.is_frozen is False


def test_unfreeze_allows_operations():
    acc = Account("ACC1234567", "Alice", Decimal("100"))
    acc.freeze()
    acc.unfreeze()
    acc.deposit(Decimal("50"))
    assert acc.balance == Decimal("150")


# ──────────────────────────────────────────────────────────
#  Transaction history
# ──────────────────────────────────────────────────────────

def test_get_transaction_history_returns_most_recent_first():
    acc = Account("ACC1234567", "Alice")
    acc.deposit(Decimal("10"))
    acc.deposit(Decimal("20"))
    acc.deposit(Decimal("30"))
    history = acc.get_transaction_history()
    assert len(history) == 3
    assert history[0]["amount"] == Decimal("30")
    assert history[2]["amount"] == Decimal("10")


def test_get_transaction_history_with_limit():
    acc = Account("ACC1234567", "Alice")
    acc.deposit(Decimal("10"))
    acc.deposit(Decimal("20"))
    acc.deposit(Decimal("30"))
    history = acc.get_transaction_history(limit=2)
    assert len(history) == 2
    assert history[0]["amount"] == Decimal("30")


def test_get_transaction_history_with_limit_zero():
    acc = Account("ACC1234567", "Alice")
    acc.deposit(Decimal("10"))
    history = acc.get_transaction_history(limit=0)
    assert history == []


def test_get_transaction_history_with_negative_limit_raises():
    acc = Account("ACC1234567", "Alice")
    with pytest.raises(ValueError, match="limit must be non-negative"):
        acc.get_transaction_history(limit=-1)


def test_get_transaction_history_empty():
    acc = Account("ACC1234567", "Alice")
    assert acc.get_transaction_history() == []
