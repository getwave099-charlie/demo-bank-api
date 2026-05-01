"""Transaction handling for transfers between accounts."""
from decimal import Decimal
from .account import Account, InvalidAmountError


class TransferError(Exception):
    """Raised on transfer failure."""
    pass


def transfer(from_account: Account, to_account: Account, amount) -> dict:
    """
    Transfer funds from one account to another.
    Returns a transfer receipt dict.
    """
    amount = Decimal(str(amount))

    if from_account.account_id == to_account.account_id:
        raise TransferError("Cannot transfer to the same account")
    if from_account.is_frozen or to_account.is_frozen:
        raise TransferError("One or both accounts are frozen")
    if amount <= 0:
        raise InvalidAmountError("Transfer amount must be positive")

    # Withdraw from source first
    from_account.withdraw(amount)
    try:
        to_account.deposit(amount)
    except Exception as e:
        # Roll back the withdrawal if deposit fails
        from_account.deposit(amount)
        raise TransferError(f"Transfer failed and was rolled back: {e}")

    return {
        "from": from_account.account_id,
        "to": to_account.account_id,
        "amount": amount,
        "status": "completed",
    }


def calculate_transfer_fee(amount, is_international: bool = False) -> Decimal:
    """Calculate transfer fee based on amount and type."""
    amount = Decimal(str(amount))
    if amount <= 0:
        raise InvalidAmountError("Amount must be positive to calculate a fee")

    if is_international:
        # International: 1% with $10 minimum, $50 max
        fee = amount * Decimal("0.01")
        if fee < Decimal("10"):
            fee = Decimal("10")
        if fee > Decimal("50"):
            fee = Decimal("50")
        return fee
    else:
        # Domestic: flat $1, free for amounts under $100
        if amount < Decimal("100"):
            return Decimal("0")
        return Decimal("1")


def batch_transfer(from_account: Account, transfers: list) -> list:
    """
    Run a list of transfers from a single source account.
    Each item in `transfers` should be a dict like:
        {"to": Account, "amount": Decimal}
    Returns a list of receipts. Stops on first failure.
    """
    receipts = []
    for item in transfers:
        receipt = transfer(from_account, item["to"], item["amount"])
        receipts.append(receipt)
    return receipts
