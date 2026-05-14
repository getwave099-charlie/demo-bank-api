"""Comprehensive tests for transfer and fee calculation logic."""
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.account import Account, InsufficientFundsError, InvalidAmountError
from src.transaction import transfer, calculate_transfer_fee, batch_transfer, TransferError


# ---------------------------------------------------------------------------
# Helper – build a funded account
# ---------------------------------------------------------------------------

def make_account(account_id: str, balance: Decimal = Decimal("0")) -> Account:
    return Account(account_id, "Owner", balance)


# ---------------------------------------------------------------------------
# transfer – happy path
# ---------------------------------------------------------------------------

class TestTransfer:

    def test_transfer_moves_funds(self):
        a = make_account("AAAA111111", Decimal("500"))
        b = make_account("BBBB222222")
        receipt = transfer(a, b, Decimal("200"))
        assert a.balance == Decimal("300")
        assert b.balance == Decimal("200")
        assert receipt["status"] == "completed"
        assert receipt["from"] == "AAAA111111"
        assert receipt["to"] == "BBBB222222"
        assert receipt["amount"] == Decimal("200")

    def test_transfer_entire_balance(self):
        a = make_account("AAAA111111", Decimal("100"))
        b = make_account("BBBB222222")
        transfer(a, b, Decimal("100"))
        assert a.balance == Decimal("0")
        assert b.balance == Decimal("100")

    def test_transfer_string_amount(self):
        a = make_account("AAAA111111", Decimal("500"))
        b = make_account("BBBB222222")
        transfer(a, b, "100.50")
        assert a.balance == Decimal("399.50")
        assert b.balance == Decimal("100.50")


# ---------------------------------------------------------------------------
# transfer – error paths
# ---------------------------------------------------------------------------

class TestTransferErrors:

    def test_transfer_same_account_raises(self):
        a = make_account("AAAA111111", Decimal("500"))
        with pytest.raises(TransferError, match="same account"):
            transfer(a, a, Decimal("10"))

    def test_transfer_from_frozen_account_raises(self):
        a = make_account("AAAA111111", Decimal("500"))
        b = make_account("BBBB222222")
        a.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("10"))

    def test_transfer_to_frozen_account_raises(self):
        a = make_account("AAAA111111", Decimal("500"))
        b = make_account("BBBB222222")
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("10"))

    def test_transfer_both_frozen_raises(self):
        a = make_account("AAAA111111", Decimal("500"))
        b = make_account("BBBB222222")
        a.freeze()
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("10"))

    def test_transfer_zero_amount_raises(self):
        a = make_account("AAAA111111", Decimal("500"))
        b = make_account("BBBB222222")
        with pytest.raises(InvalidAmountError, match="positive"):
            transfer(a, b, Decimal("0"))

    def test_transfer_negative_amount_raises(self):
        a = make_account("AAAA111111", Decimal("500"))
        b = make_account("BBBB222222")
        with pytest.raises(InvalidAmountError, match="positive"):
            transfer(a, b, Decimal("-10"))

    def test_transfer_insufficient_funds_raises(self):
        a = make_account("AAAA111111", Decimal("50"))
        b = make_account("BBBB222222")
        with pytest.raises(InsufficientFundsError):
            transfer(a, b, Decimal("100"))

    def test_transfer_rollback_on_deposit_failure(self):
        a = make_account("AAAA111111", Decimal("500"))
        b = make_account("BBBB222222")
        with patch.object(b, "deposit", side_effect=Exception("deposit failure")):
            with pytest.raises(TransferError, match="rolled back"):
                transfer(a, b, Decimal("100"))
        assert a.balance == Decimal("500")  # balance restored after rollback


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

    def test_domestic_above_100_is_one_dollar(self):
        assert calculate_transfer_fee(Decimal("5000")) == Decimal("1")

    def test_domestic_one_cent(self):
        assert calculate_transfer_fee(Decimal("0.01")) == Decimal("0")

    def test_domestic_string_amount(self):
        assert calculate_transfer_fee("150") == Decimal("1")


# ---------------------------------------------------------------------------
# calculate_transfer_fee – international
# ---------------------------------------------------------------------------

class TestInternationalFee:

    def test_international_minimum_fee(self):
        # 1% of $500 = $5 < $10 minimum → $10
        assert calculate_transfer_fee(Decimal("500"), is_international=True) == Decimal("10")

    def test_international_one_percent(self):
        # 1% of $2000 = $20 (between $10 and $50)
        assert calculate_transfer_fee(Decimal("2000"), is_international=True) == Decimal("20")

    def test_international_max_fee_cap(self):
        # 1% of $10000 = $100 > $50 max → $50
        assert calculate_transfer_fee(Decimal("10000"), is_international=True) == Decimal("50")

    def test_international_exactly_at_min_threshold(self):
        # 1% of $1000 = $10 (exactly at minimum)
        assert calculate_transfer_fee(Decimal("1000"), is_international=True) == Decimal("10")

    def test_international_exactly_at_max_threshold(self):
        # 1% of $5000 = $50 (exactly at max)
        assert calculate_transfer_fee(Decimal("5000"), is_international=True) == Decimal("50")

    def test_international_small_amount_gets_minimum(self):
        # 1% of $1 = $0.01 < $10 → $10
        assert calculate_transfer_fee(Decimal("1"), is_international=True) == Decimal("10")


# ---------------------------------------------------------------------------
# calculate_transfer_fee – error paths
# ---------------------------------------------------------------------------

class TestFeeErrors:

    def test_fee_zero_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("0"))

    def test_fee_negative_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("-10"))


# ---------------------------------------------------------------------------
# batch_transfer
# ---------------------------------------------------------------------------

class TestBatchTransfer:

    def test_batch_transfer_all_succeed(self):
        src = make_account("AAAA111111", Decimal("1000"))
        t1 = make_account("BBBB222222")
        t2 = make_account("CCCC333333")
        transfers = [
            {"to": t1, "amount": Decimal("200")},
            {"to": t2, "amount": Decimal("300")},
        ]
        receipts = batch_transfer(src, transfers)
        assert len(receipts) == 2
        assert src.balance == Decimal("500")
        assert t1.balance == Decimal("200")
        assert t2.balance == Decimal("300")

    def test_batch_transfer_stops_on_first_failure(self):
        src = make_account("AAAA111111", Decimal("100"))
        t1 = make_account("BBBB222222")
        t2 = make_account("CCCC333333")
        transfers = [
            {"to": t1, "amount": Decimal("80")},
            {"to": t2, "amount": Decimal("80")},  # insufficient funds
        ]
        with pytest.raises(InsufficientFundsError):
            batch_transfer(src, transfers)
        # First transfer went through but second failed
        assert t1.balance == Decimal("80")
        assert t2.balance == Decimal("0")

    def test_batch_transfer_empty_list(self):
        src = make_account("AAAA111111", Decimal("1000"))
        receipts = batch_transfer(src, [])
        assert receipts == []
        assert src.balance == Decimal("1000")

    def test_batch_transfer_single_item(self):
        src = make_account("AAAA111111", Decimal("1000"))
        t1 = make_account("BBBB222222")
        receipts = batch_transfer(src, [{"to": t1, "amount": Decimal("500")}])
        assert len(receipts) == 1
        assert src.balance == Decimal("500")
