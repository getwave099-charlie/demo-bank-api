"""Basic tests for Account. Coverage is intentionally low to leave room for Devin."""
from decimal import Decimal
from src.account import Account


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
