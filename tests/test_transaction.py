"""Comprehensive tests for transaction handling and fee calculations."""
from decimal import Decimal
from unittest.mock import patch
import pytest
from src.account import Account, InvalidAmountError, InsufficientFundsError
from src.transaction import transfer, calculate_transfer_fee, batch_transfer, TransferError


# ──────────────────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────────────────

def _make_accounts(bal_a="1000", bal_b="500"):
    a = Account("ACCSOURCE01", "Alice", Decimal(bal_a))
    b = Account("ACCTARGET01", "Bob", Decimal(bal_b))
    return a, b


# ──────────────────────────────────────────────────────────
#  transfer – happy path
# ──────────────────────────────────────────────────────────

def test_transfer_success():
    a, b = _make_accounts()
    receipt = transfer(a, b, Decimal("200"))
    assert a.balance == Decimal("800")
    assert b.balance == Decimal("700")
    assert receipt["status"] == "completed"
    assert receipt["amount"] == Decimal("200")
    assert receipt["from"] == "ACCSOURCE01"
    assert receipt["to"] == "ACCTARGET01"


def test_transfer_entire_balance():
    a, b = _make_accounts()
    transfer(a, b, Decimal("1000"))
    assert a.balance == Decimal("0")
    assert b.balance == Decimal("1500")


def test_transfer_small_amount():
    a, b = _make_accounts()
    transfer(a, b, Decimal("0.01"))
    assert a.balance == Decimal("999.99")
    assert b.balance == Decimal("500.01")


# ──────────────────────────────────────────────────────────
#  transfer – error paths
# ──────────────────────────────────────────────────────────

def test_transfer_to_same_account_raises():
    a = Account("ACCSOURCE01", "Alice", Decimal("100"))
    with pytest.raises(TransferError, match="Cannot transfer to the same account"):
        transfer(a, a, Decimal("50"))


def test_transfer_from_frozen_account_raises():
    a, b = _make_accounts()
    a.freeze()
    with pytest.raises(TransferError, match="frozen"):
        transfer(a, b, Decimal("100"))


def test_transfer_to_frozen_account_raises():
    a, b = _make_accounts()
    b.freeze()
    with pytest.raises(TransferError, match="frozen"):
        transfer(a, b, Decimal("100"))


def test_transfer_both_frozen_raises():
    a, b = _make_accounts()
    a.freeze()
    b.freeze()
    with pytest.raises(TransferError, match="frozen"):
        transfer(a, b, Decimal("100"))


def test_transfer_zero_amount_raises():
    a, b = _make_accounts()
    with pytest.raises(InvalidAmountError, match="Transfer amount must be positive"):
        transfer(a, b, Decimal("0"))


def test_transfer_negative_amount_raises():
    a, b = _make_accounts()
    with pytest.raises(InvalidAmountError, match="Transfer amount must be positive"):
        transfer(a, b, Decimal("-50"))


def test_transfer_insufficient_funds_raises():
    a, b = _make_accounts()
    with pytest.raises(InsufficientFundsError):
        transfer(a, b, Decimal("9999"))


def test_transfer_rollback_on_deposit_failure():
    a, b = _make_accounts()
    original_balance_a = a.balance
    with patch.object(b, "deposit", side_effect=Exception("deposit failed")):
        with pytest.raises(TransferError, match="rolled back"):
            transfer(a, b, Decimal("100"))
    assert a.balance == original_balance_a


# ──────────────────────────────────────────────────────────
#  calculate_transfer_fee – domestic
# ──────────────────────────────────────────────────────────

def test_domestic_fee_under_100_is_free():
    assert calculate_transfer_fee(Decimal("50")) == Decimal("0")


def test_domestic_fee_at_99_99_is_free():
    assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")


def test_domestic_fee_at_100_is_one_dollar():
    assert calculate_transfer_fee(Decimal("100")) == Decimal("1")


def test_domestic_fee_large_amount():
    assert calculate_transfer_fee(Decimal("100000")) == Decimal("1")


# ──────────────────────────────────────────────────────────
#  calculate_transfer_fee – international
# ──────────────────────────────────────────────────────────

def test_international_fee_minimum_10():
    fee = calculate_transfer_fee(Decimal("500"), is_international=True)
    assert fee == Decimal("10")


def test_international_fee_1_percent():
    fee = calculate_transfer_fee(Decimal("2000"), is_international=True)
    assert fee == Decimal("20")


def test_international_fee_maximum_50():
    fee = calculate_transfer_fee(Decimal("10000"), is_international=True)
    assert fee == Decimal("50")


def test_international_fee_exactly_at_50_cap():
    fee = calculate_transfer_fee(Decimal("5000"), is_international=True)
    assert fee == Decimal("50")


def test_international_fee_above_cap():
    fee = calculate_transfer_fee(Decimal("999999"), is_international=True)
    assert fee == Decimal("50")


# ──────────────────────────────────────────────────────────
#  calculate_transfer_fee – error paths
# ──────────────────────────────────────────────────────────

def test_fee_zero_amount_raises():
    with pytest.raises(InvalidAmountError, match="Amount must be positive"):
        calculate_transfer_fee(Decimal("0"))


def test_fee_negative_amount_raises():
    with pytest.raises(InvalidAmountError, match="Amount must be positive"):
        calculate_transfer_fee(Decimal("-100"))


# ──────────────────────────────────────────────────────────
#  batch_transfer – happy path
# ──────────────────────────────────────────────────────────

def test_batch_transfer_success():
    source = Account("ACCSOURCE01", "Alice", Decimal("1000"))
    dest1 = Account("ACCTARGET01", "Bob", Decimal("0"))
    dest2 = Account("ACCTARGET02", "Carol", Decimal("0"))
    transfers = [
        {"to": dest1, "amount": Decimal("200")},
        {"to": dest2, "amount": Decimal("300")},
    ]
    receipts = batch_transfer(source, transfers)
    assert len(receipts) == 2
    assert source.balance == Decimal("500")
    assert dest1.balance == Decimal("200")
    assert dest2.balance == Decimal("300")


def test_batch_transfer_empty_list():
    source = Account("ACCSOURCE01", "Alice", Decimal("1000"))
    receipts = batch_transfer(source, [])
    assert receipts == []
    assert source.balance == Decimal("1000")


# ──────────────────────────────────────────────────────────
#  batch_transfer – failure stops processing
# ──────────────────────────────────────────────────────────

def test_batch_transfer_stops_on_failure():
    source = Account("ACCSOURCE01", "Alice", Decimal("100"))
    dest1 = Account("ACCTARGET01", "Bob", Decimal("0"))
    dest2 = Account("ACCTARGET02", "Carol", Decimal("0"))
    transfers = [
        {"to": dest1, "amount": Decimal("80")},
        {"to": dest2, "amount": Decimal("80")},  # will fail – only 20 left
    ]
    with pytest.raises(InsufficientFundsError):
        batch_transfer(source, transfers)
    # First transfer completed, second failed
    assert dest1.balance == Decimal("80")
    assert dest2.balance == Decimal("0")
    assert source.balance == Decimal("20")
