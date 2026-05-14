"""Comprehensive tests for transaction operations — transfers, fees, and batch processing."""
import pytest
from decimal import Decimal
from unittest.mock import patch, MagicMock
from src.account import Account, InsufficientFundsError, InvalidAmountError
from src.transaction import transfer, calculate_transfer_fee, batch_transfer, TransferError


def _account(aid, name="Owner", balance=Decimal("1000")):
    return Account(aid, name, balance)


# ── Single Transfer ──────────────────────────────────────────────────────────

class TestTransfer:
    def test_transfer_success(self):
        a = _account("ACCT000001A")
        b = _account("ACCT000002B", balance=Decimal("0"))
        receipt = transfer(a, b, Decimal("200"))
        assert receipt["status"] == "completed"
        assert receipt["amount"] == Decimal("200")
        assert receipt["from"] == "ACCT000001A"
        assert receipt["to"] == "ACCT000002B"
        assert a.balance == Decimal("800")
        assert b.balance == Decimal("200")

    def test_transfer_updates_transaction_histories(self):
        a = _account("ACCT000001A")
        b = _account("ACCT000002B", balance=Decimal("0"))
        transfer(a, b, Decimal("100"))
        assert len(a.transactions) == 1
        assert a.transactions[0]["type"] == "withdraw"
        assert len(b.transactions) == 1
        assert b.transactions[0]["type"] == "deposit"

    def test_transfer_same_account_raises(self):
        a = _account("ACCT000001A")
        with pytest.raises(TransferError, match="Cannot transfer to the same account"):
            transfer(a, a, Decimal("50"))

    def test_transfer_frozen_source_raises(self):
        a = _account("ACCT000001A")
        b = _account("ACCT000002B")
        a.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("50"))

    def test_transfer_frozen_destination_raises(self):
        a = _account("ACCT000001A")
        b = _account("ACCT000002B")
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("50"))

    def test_transfer_both_frozen_raises(self):
        a = _account("ACCT000001A")
        b = _account("ACCT000002B")
        a.freeze()
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("50"))

    def test_transfer_zero_amount_raises(self):
        a = _account("ACCT000001A")
        b = _account("ACCT000002B")
        with pytest.raises(InvalidAmountError, match="must be positive"):
            transfer(a, b, Decimal("0"))

    def test_transfer_negative_amount_raises(self):
        a = _account("ACCT000001A")
        b = _account("ACCT000002B")
        with pytest.raises(InvalidAmountError, match="must be positive"):
            transfer(a, b, Decimal("-50"))

    def test_transfer_insufficient_funds_raises(self):
        a = _account("ACCT000001A", balance=Decimal("10"))
        b = _account("ACCT000002B")
        with pytest.raises(InsufficientFundsError):
            transfer(a, b, Decimal("100"))

    def test_transfer_entire_balance(self):
        a = _account("ACCT000001A", balance=Decimal("500"))
        b = _account("ACCT000002B", balance=Decimal("0"))
        transfer(a, b, Decimal("500"))
        assert a.balance == Decimal("0")
        assert b.balance == Decimal("500")

    def test_transfer_accepts_int_amount(self):
        a = _account("ACCT000001A")
        b = _account("ACCT000002B", balance=Decimal("0"))
        receipt = transfer(a, b, 100)
        assert receipt["amount"] == Decimal("100")

    def test_transfer_rollback_on_deposit_failure(self):
        a = _account("ACCT000001A", balance=Decimal("500"))
        b = _account("ACCT000002B")
        b.freeze()  # deposit will fail
        # But frozen check is at top-level, so we need to mock deposit to fail
        original_balance = a.balance
        b.unfreeze()  # unfreeze so transfer() frozen-check passes
        with patch.object(b, "deposit", side_effect=Exception("Deposit blocked")):
            with pytest.raises(TransferError, match="rolled back"):
                transfer(a, b, Decimal("200"))
        # Source account balance must be restored
        assert a.balance == original_balance


# ── Fee Calculation ──────────────────────────────────────────────────────────

class TestCalculateTransferFee:
    # Domestic
    def test_domestic_under_100_is_free(self):
        assert calculate_transfer_fee(Decimal("50")) == Decimal("0")

    def test_domestic_exactly_99_99_is_free(self):
        assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")

    def test_domestic_exactly_100_costs_one_dollar(self):
        assert calculate_transfer_fee(Decimal("100")) == Decimal("1")

    def test_domestic_above_100_costs_one_dollar(self):
        assert calculate_transfer_fee(Decimal("5000")) == Decimal("1")

    def test_domestic_small_amount(self):
        assert calculate_transfer_fee(Decimal("0.01")) == Decimal("0")

    # International
    def test_international_minimum_fee(self):
        # 1% of 500 = 5, below $10 min → $10
        assert calculate_transfer_fee(Decimal("500"), is_international=True) == Decimal("10")

    def test_international_maximum_fee(self):
        # 1% of 10000 = 100, above $50 max → $50
        assert calculate_transfer_fee(Decimal("10000"), is_international=True) == Decimal("50")

    def test_international_mid_range(self):
        # 1% of 2000 = 20, within 10–50 range
        assert calculate_transfer_fee(Decimal("2000"), is_international=True) == Decimal("20")

    def test_international_exactly_at_min_boundary(self):
        # 1% of 1000 = 10, exactly at minimum
        assert calculate_transfer_fee(Decimal("1000"), is_international=True) == Decimal("10")

    def test_international_exactly_at_max_boundary(self):
        # 1% of 5000 = 50, exactly at maximum
        assert calculate_transfer_fee(Decimal("5000"), is_international=True) == Decimal("50")

    # Error paths
    def test_fee_zero_amount_raises(self):
        with pytest.raises(InvalidAmountError, match="must be positive"):
            calculate_transfer_fee(Decimal("0"))

    def test_fee_negative_amount_raises(self):
        with pytest.raises(InvalidAmountError, match="must be positive"):
            calculate_transfer_fee(Decimal("-10"))

    def test_fee_accepts_int_input(self):
        assert calculate_transfer_fee(50) == Decimal("0")


# ── Batch Transfer ───────────────────────────────────────────────────────────

class TestBatchTransfer:
    def test_batch_transfer_success(self):
        src = _account("ACCT000001A", balance=Decimal("1000"))
        dst1 = _account("ACCT000002B", balance=Decimal("0"))
        dst2 = _account("ACCT000003C", balance=Decimal("0"))
        transfers_list = [
            {"to": dst1, "amount": Decimal("100")},
            {"to": dst2, "amount": Decimal("200")},
        ]
        receipts = batch_transfer(src, transfers_list)
        assert len(receipts) == 2
        assert receipts[0]["to"] == "ACCT000002B"
        assert receipts[1]["to"] == "ACCT000003C"
        assert src.balance == Decimal("700")
        assert dst1.balance == Decimal("100")
        assert dst2.balance == Decimal("200")

    def test_batch_transfer_stops_on_failure(self):
        src = _account("ACCT000001A", balance=Decimal("150"))
        dst1 = _account("ACCT000002B", balance=Decimal("0"))
        dst2 = _account("ACCT000003C", balance=Decimal("0"))
        transfers_list = [
            {"to": dst1, "amount": Decimal("100")},
            {"to": dst2, "amount": Decimal("200")},  # exceeds remaining 50
        ]
        with pytest.raises(InsufficientFundsError):
            batch_transfer(src, transfers_list)

    def test_batch_transfer_empty_list(self):
        src = _account("ACCT000001A")
        receipts = batch_transfer(src, [])
        assert receipts == []

    def test_batch_transfer_single_item(self):
        src = _account("ACCT000001A", balance=Decimal("500"))
        dst = _account("ACCT000002B", balance=Decimal("0"))
        receipts = batch_transfer(src, [{"to": dst, "amount": Decimal("100")}])
        assert len(receipts) == 1
        assert src.balance == Decimal("400")

    def test_batch_transfer_partial_completion_leaves_earlier_transfers_applied(self):
        """Documents that batch_transfer does NOT roll back earlier transfers on failure."""
        src = _account("ACCT000001A", balance=Decimal("300"))
        dst1 = _account("ACCT000002B", balance=Decimal("0"))
        dst2 = _account("ACCT000003C", balance=Decimal("0"))
        transfers_list = [
            {"to": dst1, "amount": Decimal("200")},
            {"to": dst2, "amount": Decimal("200")},  # will fail — only 100 left
        ]
        with pytest.raises(InsufficientFundsError):
            batch_transfer(src, transfers_list)
        # First transfer remains applied (no batch rollback)
        assert dst1.balance == Decimal("200")
        assert src.balance == Decimal("100")
