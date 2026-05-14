"""Comprehensive tests for transaction module (transfer, fees, batch)."""
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.account import Account, InsufficientFundsError, InvalidAmountError
from src.transaction import TransferError, batch_transfer, calculate_transfer_fee, transfer


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_account(aid: str, balance: Decimal = Decimal("1000")) -> Account:
    return Account(aid, "Owner", balance)


# ---------------------------------------------------------------------------
# transfer()
# ---------------------------------------------------------------------------

class TestTransfer:
    def test_transfer_moves_funds(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A", Decimal("0"))
        receipt = transfer(a, b, Decimal("200"))
        assert a.balance == Decimal("800")
        assert b.balance == Decimal("200")
        assert receipt["status"] == "completed"
        assert receipt["from"] == "ACC1234567"
        assert receipt["to"] == "ACC7654321A"
        assert receipt["amount"] == Decimal("200")

    def test_transfer_same_account_raises(self):
        a = _make_account("ACC1234567")
        with pytest.raises(TransferError, match="same account"):
            transfer(a, a, Decimal("100"))

    def test_transfer_from_frozen_account_raises(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        a.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("100"))

    def test_transfer_to_frozen_account_raises(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("100"))

    def test_transfer_both_frozen_raises(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A")
        a.freeze()
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("100"))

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

    def test_transfer_exceeds_balance_raises(self):
        a = _make_account("ACC1234567", Decimal("50"))
        b = _make_account("ACC7654321A")
        with pytest.raises(InsufficientFundsError):
            transfer(a, b, Decimal("100"))

    def test_transfer_with_int_amount(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A", Decimal("0"))
        transfer(a, b, 300)
        assert a.balance == Decimal("700")
        assert b.balance == Decimal("300")

    def test_transfer_with_string_amount(self):
        a = _make_account("ACC1234567")
        b = _make_account("ACC7654321A", Decimal("0"))
        transfer(a, b, "150.50")
        assert a.balance == Decimal("849.50")
        assert b.balance == Decimal("150.50")

    def test_transfer_rollback_on_deposit_failure(self):
        a = _make_account("ACC1234567", Decimal("500"))
        b = _make_account("ACC7654321A")
        b.freeze()
        # Bypass the frozen-account check in transfer() by freezing AFTER
        # the function starts. We simulate this by patching the deposit side.
        b_real = _make_account("ACC7654321A")  # unfrozen for the pre-check
        original_deposit = b_real.deposit

        def failing_deposit(amount):
            raise RuntimeError("Simulated deposit failure")

        with patch.object(b_real, "deposit", side_effect=failing_deposit):
            # We need to also patch is_frozen to False so transfer passes the frozen check
            b_real.is_frozen = False
            with pytest.raises(TransferError, match="rolled back"):
                transfer(a, b_real, Decimal("100"))
        # Source balance should be restored after rollback
        assert a.balance == Decimal("500")


# ---------------------------------------------------------------------------
# calculate_transfer_fee()
# ---------------------------------------------------------------------------

class TestCalculateTransferFee:
    # --- Domestic ---
    def test_domestic_under_100_is_free(self):
        assert calculate_transfer_fee(Decimal("50")) == Decimal("0")

    def test_domestic_at_99_99_is_free(self):
        assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")

    def test_domestic_at_100_flat_one_dollar(self):
        assert calculate_transfer_fee(Decimal("100")) == Decimal("1")

    def test_domestic_above_100_flat_one_dollar(self):
        assert calculate_transfer_fee(Decimal("5000")) == Decimal("1")

    def test_domestic_with_int_amount(self):
        assert calculate_transfer_fee(50) == Decimal("0")
        assert calculate_transfer_fee(200) == Decimal("1")

    # --- International ---
    def test_international_one_percent(self):
        fee = calculate_transfer_fee(Decimal("2000"), is_international=True)
        assert fee == Decimal("20")

    def test_international_minimum_ten_dollars(self):
        fee = calculate_transfer_fee(Decimal("500"), is_international=True)
        # 1% of 500 = 5, below $10 minimum
        assert fee == Decimal("10")

    def test_international_maximum_fifty_dollars(self):
        fee = calculate_transfer_fee(Decimal("10000"), is_international=True)
        # 1% of 10000 = 100, capped at $50
        assert fee == Decimal("50")

    def test_international_exactly_at_min_boundary(self):
        # 1% of 1000 = 10 → exactly at min
        fee = calculate_transfer_fee(Decimal("1000"), is_international=True)
        assert fee == Decimal("10")

    def test_international_exactly_at_max_boundary(self):
        # 1% of 5000 = 50 → exactly at max
        fee = calculate_transfer_fee(Decimal("5000"), is_international=True)
        assert fee == Decimal("50")

    # --- Invalid amounts ---
    def test_fee_zero_amount_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("0"))

    def test_fee_negative_amount_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("-100"))

    def test_fee_string_amount(self):
        assert calculate_transfer_fee("200") == Decimal("1")


# ---------------------------------------------------------------------------
# batch_transfer()
# ---------------------------------------------------------------------------

class TestBatchTransfer:
    def test_batch_transfer_all_succeed(self):
        a = _make_account("ACC1234567", Decimal("1000"))
        b = _make_account("ACC7654321A", Decimal("0"))
        c = _make_account("ACCBBBCCCD0", Decimal("0"))
        transfers = [
            {"to": b, "amount": Decimal("200")},
            {"to": c, "amount": Decimal("300")},
        ]
        receipts = batch_transfer(a, transfers)
        assert len(receipts) == 2
        assert a.balance == Decimal("500")
        assert b.balance == Decimal("200")
        assert c.balance == Decimal("300")

    def test_batch_transfer_stops_on_first_failure(self):
        a = _make_account("ACC1234567", Decimal("100"))
        b = _make_account("ACC7654321A", Decimal("0"))
        c = _make_account("ACCBBBCCCD0", Decimal("0"))
        transfers = [
            {"to": b, "amount": Decimal("80")},
            {"to": c, "amount": Decimal("50")},  # will fail — only 20 left
        ]
        with pytest.raises(InsufficientFundsError):
            batch_transfer(a, transfers)
        # First transfer completed, second did not
        assert b.balance == Decimal("80")
        assert c.balance == Decimal("0")
        assert a.balance == Decimal("20")

    def test_batch_transfer_empty_list(self):
        a = _make_account("ACC1234567", Decimal("100"))
        receipts = batch_transfer(a, [])
        assert receipts == []
        assert a.balance == Decimal("100")

    def test_batch_transfer_single_item(self):
        a = _make_account("ACC1234567", Decimal("500"))
        b = _make_account("ACC7654321A", Decimal("0"))
        receipts = batch_transfer(a, [{"to": b, "amount": Decimal("100")}])
        assert len(receipts) == 1
        assert a.balance == Decimal("400")
