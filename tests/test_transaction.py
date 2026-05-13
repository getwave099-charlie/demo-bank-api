"""Comprehensive tests for src/transaction.py."""
import pytest
from decimal import Decimal
from unittest.mock import patch
from src.account import Account, InsufficientFundsError, InvalidAmountError
from src.transaction import transfer, calculate_transfer_fee, batch_transfer, TransferError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_account(aid="ACC1234567", name="Alice", balance="1000"):
    return Account(aid, name, Decimal(balance))


# ---------------------------------------------------------------------------
# transfer
# ---------------------------------------------------------------------------

class TestTransfer:

    def test_successful_transfer(self):
        src = _make_account("SRC1234567", balance="500")
        dst = _make_account("DST1234567", name="Bob", balance="100")
        receipt = transfer(src, dst, Decimal("200"))

        assert receipt["status"] == "completed"
        assert receipt["amount"] == Decimal("200")
        assert src.balance == Decimal("300")
        assert dst.balance == Decimal("300")

    def test_transfer_same_account_raises_error(self):
        acc = _make_account()
        with pytest.raises(TransferError, match="same account"):
            transfer(acc, acc, Decimal("100"))

    def test_transfer_frozen_source_raises_error(self):
        src = _make_account("SRC1234567")
        dst = _make_account("DST1234567", name="Bob")
        src.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("100"))

    def test_transfer_frozen_destination_raises_error(self):
        src = _make_account("SRC1234567")
        dst = _make_account("DST1234567", name="Bob")
        dst.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("100"))

    def test_transfer_both_frozen_raises_error(self):
        src = _make_account("SRC1234567")
        dst = _make_account("DST1234567", name="Bob")
        src.freeze()
        dst.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("100"))

    def test_transfer_zero_amount_raises_invalid_amount(self):
        src = _make_account("SRC1234567")
        dst = _make_account("DST1234567", name="Bob")
        with pytest.raises(InvalidAmountError):
            transfer(src, dst, Decimal("0"))

    def test_transfer_negative_amount_raises_invalid_amount(self):
        src = _make_account("SRC1234567")
        dst = _make_account("DST1234567", name="Bob")
        with pytest.raises(InvalidAmountError):
            transfer(src, dst, Decimal("-50"))

    def test_transfer_exceeding_balance_raises_insufficient_funds(self):
        src = _make_account("SRC1234567", balance="100")
        dst = _make_account("DST1234567", name="Bob")
        with pytest.raises(InsufficientFundsError):
            transfer(src, dst, Decimal("200"))

    def test_transfer_rollback_on_deposit_failure(self):
        src = _make_account("SRC1234567", balance="500")
        dst = _make_account("DST1234567", name="Bob")
        original_balance = src.balance

        with patch.object(dst, "deposit", side_effect=Exception("simulated failure")):
            with pytest.raises(TransferError, match="rolled back"):
                transfer(src, dst, Decimal("100"))

        assert src.balance == original_balance

    def test_transfer_entire_balance(self):
        src = _make_account("SRC1234567", balance="500")
        dst = _make_account("DST1234567", name="Bob", balance="0")
        receipt = transfer(src, dst, Decimal("500"))
        assert src.balance == Decimal("0")
        assert dst.balance == Decimal("500")
        assert receipt["status"] == "completed"

    def test_transfer_string_amount(self):
        src = _make_account("SRC1234567", balance="500")
        dst = _make_account("DST1234567", name="Bob")
        receipt = transfer(src, dst, "100")
        assert receipt["amount"] == Decimal("100")


# ---------------------------------------------------------------------------
# calculate_transfer_fee
# ---------------------------------------------------------------------------

class TestCalculateTransferFee:

    # Domestic fees
    def test_domestic_under_100_is_free(self):
        assert calculate_transfer_fee(Decimal("50")) == Decimal("0")

    def test_domestic_at_99_99_is_free(self):
        assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")

    def test_domestic_at_100_is_one_dollar(self):
        assert calculate_transfer_fee(Decimal("100")) == Decimal("1")

    def test_domestic_large_amount_is_one_dollar(self):
        assert calculate_transfer_fee(Decimal("100000")) == Decimal("1")

    # International fees
    def test_international_minimum_fee_10(self):
        # 1% of $500 = $5, below $10 min → $10
        assert calculate_transfer_fee(Decimal("500"), is_international=True) == Decimal("10")

    def test_international_percent_fee(self):
        # 1% of $2000 = $20
        assert calculate_transfer_fee(Decimal("2000"), is_international=True) == Decimal("20")

    def test_international_maximum_fee_50(self):
        # 1% of $10000 = $100, above $50 max → $50
        assert calculate_transfer_fee(Decimal("10000"), is_international=True) == Decimal("50")

    def test_international_exactly_at_minimum_boundary(self):
        # 1% of $1000 = $10 exactly → $10
        assert calculate_transfer_fee(Decimal("1000"), is_international=True) == Decimal("10")

    def test_international_exactly_at_maximum_boundary(self):
        # 1% of $5000 = $50 exactly → $50
        assert calculate_transfer_fee(Decimal("5000"), is_international=True) == Decimal("50")

    # Error paths
    def test_fee_zero_amount_raises_error(self):
        with pytest.raises(InvalidAmountError):
            calculate_transfer_fee(Decimal("0"))

    def test_fee_negative_amount_raises_error(self):
        with pytest.raises(InvalidAmountError):
            calculate_transfer_fee(Decimal("-100"))

    def test_fee_string_amount(self):
        assert calculate_transfer_fee("200") == Decimal("1")


# ---------------------------------------------------------------------------
# batch_transfer
# ---------------------------------------------------------------------------

class TestBatchTransfer:

    def test_batch_transfer_multiple_success(self):
        src = _make_account("SRC1234567", balance="1000")
        dst1 = _make_account("DST1234567", name="Bob", balance="0")
        dst2 = _make_account("DST7654321", name="Carol", balance="0")

        transfers = [
            {"to": dst1, "amount": Decimal("200")},
            {"to": dst2, "amount": Decimal("300")},
        ]
        receipts = batch_transfer(src, transfers)
        assert len(receipts) == 2
        assert src.balance == Decimal("500")
        assert dst1.balance == Decimal("200")
        assert dst2.balance == Decimal("300")

    def test_batch_transfer_stops_on_failure_and_does_not_rollback_previous(self):
        src = _make_account("SRC1234567", balance="300")
        dst1 = _make_account("DST1234567", name="Bob", balance="0")
        dst2 = _make_account("DST7654321", name="Carol", balance="0")

        transfers = [
            {"to": dst1, "amount": Decimal("200")},
            {"to": dst2, "amount": Decimal("200")},  # exceeds remaining 100
        ]
        with pytest.raises(InsufficientFundsError):
            batch_transfer(src, transfers)

        # First transfer succeeded, second failed — no batch rollback
        assert dst1.balance == Decimal("200")
        assert src.balance == Decimal("100")

    def test_batch_transfer_empty_list(self):
        src = _make_account("SRC1234567", balance="1000")
        receipts = batch_transfer(src, [])
        assert receipts == []
        assert src.balance == Decimal("1000")

    def test_batch_transfer_single_item(self):
        src = _make_account("SRC1234567", balance="1000")
        dst = _make_account("DST1234567", name="Bob", balance="0")
        receipts = batch_transfer(src, [{"to": dst, "amount": Decimal("100")}])
        assert len(receipts) == 1
        assert src.balance == Decimal("900")
