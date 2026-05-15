"""Comprehensive tests for transfer, fee calculation, and batch transfers."""
from decimal import Decimal
from unittest.mock import patch
import pytest
from src.account import Account, InsufficientFundsError, InvalidAmountError
from src.transaction import transfer, calculate_transfer_fee, batch_transfer, TransferError


# ─── Transfer ──────────────────────────────────────────────────────────────────

class TestTransfer:
    """Verify account-to-account transfer logic including rollback."""

    def _make_accounts(self, bal1="1000", bal2="500"):
        a = Account("ACCSOURCE01", "Alice", Decimal(bal1))
        b = Account("ACCTARGET01", "Bob", Decimal(bal2))
        return a, b

    def test_transfer_success(self):
        src, dst = self._make_accounts()
        receipt = transfer(src, dst, Decimal("200"))
        assert src.balance == Decimal("800")
        assert dst.balance == Decimal("700")
        assert receipt["status"] == "completed"
        assert receipt["amount"] == Decimal("200")
        assert receipt["from"] == "ACCSOURCE01"
        assert receipt["to"] == "ACCTARGET01"

    def test_transfer_exact_balance(self):
        src, dst = self._make_accounts("100", "0")
        transfer(src, dst, Decimal("100"))
        assert src.balance == Decimal("0")
        assert dst.balance == Decimal("100")

    def test_transfer_small_amount(self):
        src, dst = self._make_accounts()
        transfer(src, dst, Decimal("0.01"))
        assert src.balance == Decimal("999.99")
        assert dst.balance == Decimal("500.01")

    def test_transfer_raises_on_same_account(self):
        acc = Account("ACCSOURCE01", "Alice", Decimal("100"))
        with pytest.raises(TransferError, match="Cannot transfer to the same account"):
            transfer(acc, acc, Decimal("10"))

    def test_transfer_raises_when_source_frozen(self):
        src, dst = self._make_accounts()
        src.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("10"))

    def test_transfer_raises_when_destination_frozen(self):
        src, dst = self._make_accounts()
        dst.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("10"))

    def test_transfer_raises_when_both_frozen(self):
        src, dst = self._make_accounts()
        src.freeze()
        dst.freeze()
        with pytest.raises(TransferError, match="frozen"):
            transfer(src, dst, Decimal("10"))

    def test_transfer_raises_on_zero_amount(self):
        src, dst = self._make_accounts()
        with pytest.raises(InvalidAmountError, match="Transfer amount must be positive"):
            transfer(src, dst, Decimal("0"))

    def test_transfer_raises_on_negative_amount(self):
        src, dst = self._make_accounts()
        with pytest.raises(InvalidAmountError, match="Transfer amount must be positive"):
            transfer(src, dst, Decimal("-50"))

    def test_transfer_raises_insufficient_funds(self):
        src, dst = self._make_accounts("50", "0")
        with pytest.raises(InsufficientFundsError):
            transfer(src, dst, Decimal("100"))

    def test_transfer_rollback_on_deposit_failure(self):
        """If the deposit into to_account fails, the withdrawal should be rolled back."""
        src, dst = self._make_accounts()
        original_balance = src.balance
        # Simulate deposit failure by freezing destination mid-transfer
        with patch.object(dst, "deposit", side_effect=Exception("simulated failure")):
            with pytest.raises(TransferError, match="rolled back"):
                transfer(src, dst, Decimal("100"))
        # Source balance should be restored
        assert src.balance == original_balance

    def test_transfer_with_string_amount(self):
        src, dst = self._make_accounts()
        transfer(src, dst, "200")
        assert src.balance == Decimal("800")

    def test_transfer_with_integer_amount(self):
        src, dst = self._make_accounts()
        transfer(src, dst, 200)
        assert src.balance == Decimal("800")


# ─── Fee Calculation ───────────────────────────────────────────────────────────

class TestCalculateTransferFee:
    """Verify domestic and international fee tiers."""

    # Domestic transfers
    def test_domestic_free_under_100(self):
        assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")

    def test_domestic_free_at_one_dollar(self):
        assert calculate_transfer_fee(Decimal("1")) == Decimal("0")

    def test_domestic_flat_fee_at_100(self):
        assert calculate_transfer_fee(Decimal("100")) == Decimal("1")

    def test_domestic_flat_fee_above_100(self):
        assert calculate_transfer_fee(Decimal("5000")) == Decimal("1")

    def test_domestic_free_at_99_99(self):
        assert calculate_transfer_fee(Decimal("99.99")) == Decimal("0")

    # International transfers
    def test_international_minimum_fee(self):
        # 1% of $500 = $5, but min is $10
        assert calculate_transfer_fee(Decimal("500"), is_international=True) == Decimal("10")

    def test_international_one_percent(self):
        # 1% of $2000 = $20, between min and max
        assert calculate_transfer_fee(Decimal("2000"), is_international=True) == Decimal("20")

    def test_international_maximum_fee(self):
        # 1% of $10000 = $100, but max is $50
        assert calculate_transfer_fee(Decimal("10000"), is_international=True) == Decimal("50")

    def test_international_exact_min_boundary(self):
        # 1% of $1000 = $10, exactly the minimum
        assert calculate_transfer_fee(Decimal("1000"), is_international=True) == Decimal("10")

    def test_international_exact_max_boundary(self):
        # 1% of $5000 = $50, exactly the maximum
        assert calculate_transfer_fee(Decimal("5000"), is_international=True) == Decimal("50")

    # Error cases
    def test_fee_raises_on_zero_amount(self):
        with pytest.raises(InvalidAmountError, match="Amount must be positive"):
            calculate_transfer_fee(Decimal("0"))

    def test_fee_raises_on_negative_amount(self):
        with pytest.raises(InvalidAmountError, match="Amount must be positive"):
            calculate_transfer_fee(Decimal("-100"))

    def test_fee_with_string_amount(self):
        assert calculate_transfer_fee("150") == Decimal("1")

    def test_fee_with_integer_amount(self):
        assert calculate_transfer_fee(50) == Decimal("0")


# ─── Batch Transfer ────────────────────────────────────────────────────────────

class TestBatchTransfer:
    """Verify batch transfer behavior including failure semantics."""

    def test_batch_transfer_all_success(self):
        src = Account("ACCSOURCE01", "Alice", Decimal("1000"))
        dst1 = Account("ACCTARGET01", "Bob", Decimal("0"))
        dst2 = Account("ACCTARGET02", "Charlie", Decimal("0"))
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
        src = Account("ACCSOURCE01", "Alice", Decimal("150"))
        dst1 = Account("ACCTARGET01", "Bob", Decimal("0"))
        dst2 = Account("ACCTARGET02", "Charlie", Decimal("0"))
        transfers = [
            {"to": dst1, "amount": Decimal("100")},
            {"to": dst2, "amount": Decimal("200")},  # Will fail - only $50 left
        ]
        with pytest.raises(InsufficientFundsError):
            batch_transfer(src, transfers)
        # First transfer completed
        assert dst1.balance == Decimal("100")
        # Second transfer didn't happen
        assert dst2.balance == Decimal("0")

    def test_batch_transfer_empty_list(self):
        src = Account("ACCSOURCE01", "Alice", Decimal("1000"))
        receipts = batch_transfer(src, [])
        assert receipts == []
        assert src.balance == Decimal("1000")

    def test_batch_transfer_single_item(self):
        src = Account("ACCSOURCE01", "Alice", Decimal("1000"))
        dst = Account("ACCTARGET01", "Bob", Decimal("0"))
        receipts = batch_transfer(src, [{"to": dst, "amount": Decimal("50")}])
        assert len(receipts) == 1
        assert src.balance == Decimal("950")
