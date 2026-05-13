"""Comprehensive tests for src/transaction.py."""
import pytest
from decimal import Decimal
from unittest.mock import patch
from src.account import Account, InsufficientFundsError, InvalidAmountError
from src.transaction import transfer, calculate_transfer_fee, batch_transfer, TransferError


# ---------------------------------------------------------------------------
# transfer
# ---------------------------------------------------------------------------

class TestTransfer:

    def _make_accounts(self, from_bal="1000", to_bal="0"):
        a = Account("ACC1234567", "Alice", Decimal(from_bal))
        b = Account("ACC7654321", "Bob", Decimal(to_bal))
        return a, b

    def test_transfer_success(self):
        a, b = self._make_accounts()
        receipt = transfer(a, b, Decimal("200"))
        assert receipt["status"] == "completed"
        assert receipt["amount"] == Decimal("200")
        assert a.balance == Decimal("800")
        assert b.balance == Decimal("200")

    def test_transfer_returns_receipt_with_account_ids(self):
        a, b = self._make_accounts()
        receipt = transfer(a, b, Decimal("100"))
        assert receipt["from"] == "ACC1234567"
        assert receipt["to"] == "ACC7654321"

    def test_transfer_same_account_raises(self):
        a = Account("ACC1234567", "Alice", Decimal("1000"))
        with pytest.raises(TransferError, match="same account"):
            transfer(a, a, Decimal("100"))

    def test_transfer_from_frozen_account_raises(self):
        a, b = self._make_accounts()
        a.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("100"))

    def test_transfer_to_frozen_account_raises(self):
        a, b = self._make_accounts()
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("100"))

    def test_transfer_both_frozen_raises(self):
        a, b = self._make_accounts()
        a.freeze()
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(a, b, Decimal("100"))

    def test_transfer_zero_amount_raises(self):
        a, b = self._make_accounts()
        with pytest.raises(InvalidAmountError, match="positive"):
            transfer(a, b, Decimal("0"))

    def test_transfer_negative_amount_raises(self):
        a, b = self._make_accounts()
        with pytest.raises(InvalidAmountError, match="positive"):
            transfer(a, b, Decimal("-50"))

    def test_transfer_exceeds_balance_raises_insufficient_funds(self):
        a, b = self._make_accounts(from_bal="50")
        with pytest.raises(InsufficientFundsError):
            transfer(a, b, Decimal("100"))

    def test_transfer_exact_balance(self):
        a, b = self._make_accounts(from_bal="500")
        transfer(a, b, Decimal("500"))
        assert a.balance == Decimal("0")
        assert b.balance == Decimal("500")

    def test_transfer_with_string_amount(self):
        a, b = self._make_accounts()
        receipt = transfer(a, b, "300")
        assert receipt["amount"] == Decimal("300")

    def test_transfer_rollback_on_deposit_failure(self):
        """If the deposit into the target account fails, the withdrawal
        should be rolled back so the source account balance is restored."""
        a, b = self._make_accounts()
        original_balance = a.balance

        with patch.object(b, "deposit", side_effect=Exception("disk error")):
            with pytest.raises(TransferError, match="rolled back"):
                transfer(a, b, Decimal("200"))

        assert a.balance == original_balance


# ---------------------------------------------------------------------------
# calculate_transfer_fee
# ---------------------------------------------------------------------------

class TestCalculateTransferFee:

    # Domestic fees
    def test_domestic_free_under_100(self):
        assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")

    def test_domestic_free_at_1(self):
        assert calculate_transfer_fee(Decimal("1")) == Decimal("0")

    def test_domestic_flat_fee_at_100(self):
        assert calculate_transfer_fee(Decimal("100")) == Decimal("1")

    def test_domestic_flat_fee_large_amount(self):
        assert calculate_transfer_fee(Decimal("100000")) == Decimal("1")

    # International fees
    def test_international_minimum_fee_10(self):
        fee = calculate_transfer_fee(Decimal("500"), is_international=True)
        assert fee == Decimal("10")  # 1% of 500 = 5 < 10

    def test_international_percentage_fee(self):
        fee = calculate_transfer_fee(Decimal("2000"), is_international=True)
        assert fee == Decimal("20")  # 1% of 2000 = 20

    def test_international_maximum_fee_50(self):
        fee = calculate_transfer_fee(Decimal("10000"), is_international=True)
        assert fee == Decimal("50")  # 1% of 10000 = 100 > 50, capped

    def test_international_fee_at_1000_boundary(self):
        fee = calculate_transfer_fee(Decimal("1000"), is_international=True)
        assert fee == Decimal("10")  # exactly at minimum

    def test_international_fee_at_5000_boundary(self):
        fee = calculate_transfer_fee(Decimal("5000"), is_international=True)
        assert fee == Decimal("50")  # exactly at maximum

    # Error cases
    def test_fee_zero_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("0"))

    def test_fee_negative_raises(self):
        with pytest.raises(InvalidAmountError, match="positive"):
            calculate_transfer_fee(Decimal("-100"))

    def test_fee_with_string_amount(self):
        fee = calculate_transfer_fee("200")
        assert fee == Decimal("1")


# ---------------------------------------------------------------------------
# batch_transfer
# ---------------------------------------------------------------------------

class TestBatchTransfer:

    def test_batch_transfer_all_succeed(self):
        a = Account("ACC1234567", "Alice", Decimal("1000"))
        b = Account("ACC7654321", "Bob")
        c = Account("ACCAAABBBCC", "Carol")
        receipts = batch_transfer(a, [
            {"to": b, "amount": Decimal("200")},
            {"to": c, "amount": Decimal("300")},
        ])
        assert len(receipts) == 2
        assert a.balance == Decimal("500")
        assert b.balance == Decimal("200")
        assert c.balance == Decimal("300")

    def test_batch_transfer_stops_on_first_failure(self):
        a = Account("ACC1234567", "Alice", Decimal("100"))
        b = Account("ACC7654321", "Bob")
        c = Account("ACCAAABBBCC", "Carol")
        with pytest.raises(InsufficientFundsError):
            batch_transfer(a, [
                {"to": b, "amount": Decimal("80")},
                {"to": c, "amount": Decimal("80")},  # only 20 left
            ])
        assert b.balance == Decimal("80")
        assert c.balance == Decimal("0")  # never received

    def test_batch_transfer_empty_list(self):
        a = Account("ACC1234567", "Alice", Decimal("1000"))
        receipts = batch_transfer(a, [])
        assert receipts == []
        assert a.balance == Decimal("1000")

    def test_batch_transfer_single_item(self):
        a = Account("ACC1234567", "Alice", Decimal("500"))
        b = Account("ACC7654321", "Bob")
        receipts = batch_transfer(a, [{"to": b, "amount": Decimal("100")}])
        assert len(receipts) == 1
        assert a.balance == Decimal("400")

    def test_batch_transfer_to_frozen_stops(self):
        a = Account("ACC1234567", "Alice", Decimal("1000"))
        b = Account("ACC7654321", "Bob")
        b.freeze()
        with pytest.raises(TransferError, match="frozen"):
            batch_transfer(a, [{"to": b, "amount": Decimal("100")}])
        assert a.balance == Decimal("1000")
