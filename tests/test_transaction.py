"""Comprehensive tests for transaction module – transfers, fees, batch operations."""
from decimal import Decimal

import pytest

from src.account import Account, InsufficientFundsError, InvalidAmountError
from src.transaction import transfer, calculate_transfer_fee, batch_transfer, TransferError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_account(aid: str, balance: Decimal = Decimal("1000")) -> Account:
    return Account(aid, "TestOwner", balance)


# ---------------------------------------------------------------------------
# transfer – happy path
# ---------------------------------------------------------------------------

class TestTransfer:

    def test_transfer_moves_funds(self):
        src = _make_account("ACCT0000001", Decimal("500"))
        dst = _make_account("ACCT0000002", Decimal("100"))
        receipt = transfer(src, dst, Decimal("200"))
        assert src.balance == Decimal("300")
        assert dst.balance == Decimal("300")
        assert receipt["status"] == "completed"
        assert receipt["from"] == "ACCT0000001"
        assert receipt["to"] == "ACCT0000002"
        assert receipt["amount"] == Decimal("200")

    def test_transfer_exact_balance(self):
        src = _make_account("ACCT0000001", Decimal("100"))
        dst = _make_account("ACCT0000002", Decimal("0"))
        transfer(src, dst, Decimal("100"))
        assert src.balance == Decimal("0")
        assert dst.balance == Decimal("100")

    def test_transfer_integer_amount(self):
        src = _make_account("ACCT0000001", Decimal("500"))
        dst = _make_account("ACCT0000002")
        transfer(src, dst, 100)
        assert src.balance == Decimal("400")

    def test_transfer_string_amount(self):
        src = _make_account("ACCT0000001", Decimal("500"))
        dst = _make_account("ACCT0000002")
        transfer(src, dst, "50.25")
        assert src.balance == Decimal("449.75")

    def test_transfer_records_transactions_on_both_accounts(self):
        src = _make_account("ACCT0000001", Decimal("500"))
        dst = _make_account("ACCT0000002")
        transfer(src, dst, Decimal("100"))
        assert len(src.transactions) == 1
        assert src.transactions[0]["type"] == "withdraw"
        assert len(dst.transactions) == 1
        assert dst.transactions[0]["type"] == "deposit"


# ---------------------------------------------------------------------------
# transfer – error paths
# ---------------------------------------------------------------------------

class TestTransferErrors:

    def test_transfer_same_account_raises(self):
        acc = _make_account("ACCT0000001")
        with pytest.raises(TransferError, match="same account"):
            transfer(acc, acc, Decimal("10"))

    def test_transfer_from_frozen_account_raises(self):
        src = _make_account("ACCT0000001")
        dst = _make_account("ACCT0000002")
        src.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("10"))

    def test_transfer_to_frozen_account_raises(self):
        src = _make_account("ACCT0000001")
        dst = _make_account("ACCT0000002")
        dst.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("10"))

    def test_transfer_both_frozen_raises(self):
        src = _make_account("ACCT0000001")
        dst = _make_account("ACCT0000002")
        src.freeze()
        dst.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("10"))

    def test_transfer_zero_amount_raises(self):
        src = _make_account("ACCT0000001")
        dst = _make_account("ACCT0000002")
        with pytest.raises(InvalidAmountError, match="positive"):
            transfer(src, dst, Decimal("0"))

    def test_transfer_negative_amount_raises(self):
        src = _make_account("ACCT0000001")
        dst = _make_account("ACCT0000002")
        with pytest.raises(InvalidAmountError, match="positive"):
            transfer(src, dst, Decimal("-10"))

    def test_transfer_insufficient_funds_raises(self):
        src = _make_account("ACCT0000001", Decimal("10"))
        dst = _make_account("ACCT0000002")
        with pytest.raises(InsufficientFundsError):
            transfer(src, dst, Decimal("100"))

    def test_transfer_rollback_on_deposit_failure(self):
        """If the deposit side fails, the withdrawal must be rolled back."""
        src = _make_account("ACCT0000001", Decimal("500"))
        dst = _make_account("ACCT0000002")
        dst.freeze()
        # The frozen check is at the transfer level, so we need a different approach.
        # We'll verify rollback by monkeypatching the deposit method.
        original_deposit = dst.deposit

        def failing_deposit(amount):
            raise RuntimeError("Simulated deposit failure")

        dst.deposit = failing_deposit
        dst.is_frozen = False  # bypass frozen check at transfer level

        with pytest.raises(TransferError, match="rolled back"):
            transfer(src, dst, Decimal("100"))

        # Source balance should be restored
        assert src.balance == Decimal("500")


# ---------------------------------------------------------------------------
# calculate_transfer_fee – domestic
# ---------------------------------------------------------------------------

class TestDomesticTransferFee:

    def test_domestic_under_100_is_free(self):
        assert calculate_transfer_fee(Decimal("50")) == Decimal("0")

    def test_domestic_one_cent_is_free(self):
        assert calculate_transfer_fee(Decimal("0.01")) == Decimal("0")

    def test_domestic_99_99_is_free(self):
        assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")

    def test_domestic_at_100_is_one_dollar(self):
        assert calculate_transfer_fee(Decimal("100")) == Decimal("1")

    def test_domestic_above_100_is_one_dollar(self):
        assert calculate_transfer_fee(Decimal("5000")) == Decimal("1")

    def test_domestic_very_large_amount_is_one_dollar(self):
        assert calculate_transfer_fee(Decimal("99999999")) == Decimal("1")


# ---------------------------------------------------------------------------
# calculate_transfer_fee – international
# ---------------------------------------------------------------------------

class TestInternationalTransferFee:

    def test_international_minimum_fee_10(self):
        # 1% of $500 = $5, which is below minimum $10
        assert calculate_transfer_fee(Decimal("500"), is_international=True) == Decimal("10")

    def test_international_exact_min_boundary(self):
        # 1% of $1000 = $10 (exactly the minimum)
        assert calculate_transfer_fee(Decimal("1000"), is_international=True) == Decimal("10")

    def test_international_between_min_and_max(self):
        # 1% of $2000 = $20
        assert calculate_transfer_fee(Decimal("2000"), is_international=True) == Decimal("20")

    def test_international_max_fee_50(self):
        # 1% of $10000 = $100, capped at $50
        assert calculate_transfer_fee(Decimal("10000"), is_international=True) == Decimal("50")

    def test_international_exact_max_boundary(self):
        # 1% of $5000 = $50 (exactly the maximum)
        assert calculate_transfer_fee(Decimal("5000"), is_international=True) == Decimal("50")

    def test_international_very_large_amount_capped(self):
        assert calculate_transfer_fee(Decimal("1000000"), is_international=True) == Decimal("50")

    def test_international_small_amount_gets_minimum(self):
        # 1% of $1 = $0.01, below $10 minimum
        assert calculate_transfer_fee(Decimal("1"), is_international=True) == Decimal("10")


# ---------------------------------------------------------------------------
# calculate_transfer_fee – error paths
# ---------------------------------------------------------------------------

class TestTransferFeeErrors:

    def test_fee_zero_amount_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("0"))

    def test_fee_negative_amount_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("-100"))

    def test_fee_accepts_integer(self):
        assert calculate_transfer_fee(50) == Decimal("0")

    def test_fee_accepts_string(self):
        assert calculate_transfer_fee("200") == Decimal("1")


# ---------------------------------------------------------------------------
# batch_transfer
# ---------------------------------------------------------------------------

class TestBatchTransfer:

    def test_batch_transfer_all_succeed(self):
        src = _make_account("ACCT0000001", Decimal("1000"))
        dst1 = _make_account("ACCT0000002", Decimal("0"))
        dst2 = _make_account("ACCT0000003", Decimal("0"))
        transfers = [
            {"to": dst1, "amount": Decimal("100")},
            {"to": dst2, "amount": Decimal("200")},
        ]
        receipts = batch_transfer(src, transfers)
        assert len(receipts) == 2
        assert src.balance == Decimal("700")
        assert dst1.balance == Decimal("100")
        assert dst2.balance == Decimal("200")

    def test_batch_transfer_stops_on_first_failure(self):
        src = _make_account("ACCT0000001", Decimal("150"))
        dst1 = _make_account("ACCT0000002")
        dst2 = _make_account("ACCT0000003")
        transfers = [
            {"to": dst1, "amount": Decimal("100")},
            {"to": dst2, "amount": Decimal("100")},  # only 50 left
        ]
        with pytest.raises(InsufficientFundsError):
            batch_transfer(src, transfers)
        # First transfer went through; second failed
        assert dst1.balance == Decimal("1100")
        assert dst2.balance == Decimal("1000")  # unchanged

    def test_batch_transfer_empty_list(self):
        src = _make_account("ACCT0000001", Decimal("1000"))
        receipts = batch_transfer(src, [])
        assert receipts == []
        assert src.balance == Decimal("1000")

    def test_batch_transfer_single_item(self):
        src = _make_account("ACCT0000001", Decimal("500"))
        dst = _make_account("ACCT0000002")
        receipts = batch_transfer(src, [{"to": dst, "amount": Decimal("50")}])
        assert len(receipts) == 1
        assert src.balance == Decimal("450")
