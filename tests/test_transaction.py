"""Comprehensive tests for transaction module."""
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.account import Account, InsufficientFundsError, InvalidAmountError
from src.transaction import (
    TransferError,
    batch_transfer,
    calculate_transfer_fee,
    transfer,
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _make_account(aid: str, balance: Decimal = Decimal("1000")) -> Account:
    return Account(aid, f"Owner-{aid}", balance)


# ---------------------------------------------------------------------------
# transfer – happy path
# ---------------------------------------------------------------------------

class TestTransfer:

    def test_transfer_moves_funds(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A", Decimal("0"))
        receipt = transfer(a, b, Decimal("250"))
        assert a.balance == Decimal("750")
        assert b.balance == Decimal("250")
        assert receipt["status"] == "completed"
        assert receipt["from"] == "ACC1234567"
        assert receipt["to"] == "ACC7654321A"
        assert receipt["amount"] == Decimal("250")

    def test_transfer_entire_balance(self):
        a = _make_account("ACC1234567", Decimal("500"))
        b = _make_account("ACC7654321A")
        transfer(a, b, Decimal("500"))
        assert a.balance == Decimal("0")
        assert b.balance == Decimal("1500")

    def test_transfer_with_int_amount(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        transfer(a, b, 100)
        assert a.balance == Decimal("900")

    def test_transfer_small_amount(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        transfer(a, b, Decimal("0.01"))
        assert a.balance == Decimal("999.99")


# ---------------------------------------------------------------------------
# transfer – error paths
# ---------------------------------------------------------------------------

class TestTransferErrors:

    def test_transfer_same_account_raises(self):
        a = _make_account("ACC1234567")
        with pytest.raises(TransferError, match="same account"):
            transfer(a, a, Decimal("10"))

    def test_transfer_from_frozen_account_raises(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        a.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("10"))

    def test_transfer_to_frozen_account_raises(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("10"))

    def test_transfer_both_frozen_raises(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        a.freeze()
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("10"))

    def test_transfer_zero_amount_raises(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        with pytest.raises(InvalidAmountError, match="positive"):
            transfer(a, b, Decimal("0"))

    def test_transfer_negative_amount_raises(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        with pytest.raises(InvalidAmountError, match="positive"):
            transfer(a, b, Decimal("-50"))

    def test_transfer_insufficient_funds_raises(self):
        a = _make_account("ACC1234567", Decimal("10"))
        b = _make_account("ACC7654321A")
        with pytest.raises(InsufficientFundsError):
            transfer(a, b, Decimal("100"))


# ---------------------------------------------------------------------------
# transfer – rollback on deposit failure
# ---------------------------------------------------------------------------

class TestTransferRollback:

    def test_rollback_restores_sender_balance_on_deposit_failure(self):
        a = _make_account("ACC1234567", Decimal("500"))
        b = _make_account("ACC7654321A")
        original_deposit = b.deposit

        def fail_deposit(amount):
            raise RuntimeError("Simulated deposit failure")

        b.deposit = fail_deposit
        with pytest.raises(TransferError, match="rolled back"):
            transfer(a, b, Decimal("200"))
        # Sender balance should be restored
        assert a.balance == Decimal("500")


# ---------------------------------------------------------------------------
# calculate_transfer_fee – domestic
# ---------------------------------------------------------------------------

class TestDomesticFee:

    def test_domestic_under_100_is_free(self):
        assert calculate_transfer_fee(Decimal("50")) == Decimal("0")

    def test_domestic_at_99_99_is_free(self):
        assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")

    def test_domestic_at_100_is_one_dollar(self):
        assert calculate_transfer_fee(Decimal("100")) == Decimal("1")

    def test_domestic_large_amount_is_one_dollar(self):
        assert calculate_transfer_fee(Decimal("1000000")) == Decimal("1")

    def test_domestic_with_int_amount(self):
        assert calculate_transfer_fee(50) == Decimal("0")
        assert calculate_transfer_fee(200) == Decimal("1")


# ---------------------------------------------------------------------------
# calculate_transfer_fee – international
# ---------------------------------------------------------------------------

class TestInternationalFee:

    def test_international_minimum_fee(self):
        # 1% of 500 = 5, but minimum is 10
        assert calculate_transfer_fee(Decimal("500"), is_international=True) == Decimal("10")

    def test_international_exact_minimum_boundary(self):
        # 1% of 1000 = 10
        assert calculate_transfer_fee(Decimal("1000"), is_international=True) == Decimal("10")

    def test_international_normal_fee(self):
        # 1% of 2000 = 20
        assert calculate_transfer_fee(Decimal("2000"), is_international=True) == Decimal("20")

    def test_international_maximum_fee(self):
        # 1% of 10000 = 100, but max is 50
        assert calculate_transfer_fee(Decimal("10000"), is_international=True) == Decimal("50")

    def test_international_exact_maximum_boundary(self):
        # 1% of 5000 = 50
        assert calculate_transfer_fee(Decimal("5000"), is_international=True) == Decimal("50")

    def test_international_above_max(self):
        assert calculate_transfer_fee(Decimal("999999"), is_international=True) == Decimal("50")


# ---------------------------------------------------------------------------
# calculate_transfer_fee – error paths
# ---------------------------------------------------------------------------

class TestTransferFeeErrors:

    def test_fee_zero_amount_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("0"))

    def test_fee_negative_amount_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("-10"))

    def test_fee_negative_international_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("-1"), is_international=True)


# ---------------------------------------------------------------------------
# batch_transfer
# ---------------------------------------------------------------------------

class TestBatchTransfer:

    def test_batch_transfer_all_succeed(self):
        a = _make_account("ACC1234567", Decimal("1000"))
        b = _make_account("ACC7654321A")
        c = _make_account("ACCABC12345")
        transfers = [
            {"to": b, "amount": Decimal("100")},
            {"to": c, "amount": Decimal("200")},
        ]
        receipts = batch_transfer(a, transfers)
        assert len(receipts) == 2
        assert a.balance == Decimal("700")
        assert b.balance == Decimal("1100")
        assert c.balance == Decimal("1200")

    def test_batch_transfer_empty_list(self):
        a = _make_account("ACC1234567")
        assert batch_transfer(a, []) == []
        assert a.balance == Decimal("1000")

    def test_batch_transfer_stops_on_first_failure(self):
        a = _make_account("ACC1234567", Decimal("150"))
        b = _make_account("ACC7654321A")
        c = _make_account("ACCABC12345")
        transfers = [
            {"to": b, "amount": Decimal("100")},
            {"to": c, "amount": Decimal("200")},  # will fail: only 50 left
        ]
        with pytest.raises(InsufficientFundsError):
            batch_transfer(a, transfers)

    def test_batch_transfer_single_item(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        receipts = batch_transfer(a, [{"to": b, "amount": Decimal("50")}])
        assert len(receipts) == 1
        assert a.balance == Decimal("950")
