"""Bank account model and operations."""
from datetime import datetime
from decimal import Decimal


class InsufficientFundsError(Exception):
    """Raised when withdrawal exceeds balance."""
    pass


class InvalidAmountError(Exception):
    """Raised when amount is invalid (negative, zero, etc.)."""
    pass


class Account:
    """Represents a customer bank account."""

    def __init__(self, account_id: str, owner_name: str, initial_balance: Decimal = Decimal("0")):
        if not account_id or not isinstance(account_id, str):
            raise ValueError("account_id must be a non-empty string")
        if not owner_name or not isinstance(owner_name, str):
            raise ValueError("owner_name must be a non-empty string")
        if Decimal(str(initial_balance)) < 0:
            raise InvalidAmountError("Initial balance cannot be negative")

        self.account_id = account_id
        self.owner_name = owner_name
        self.balance = Decimal(str(initial_balance))
        self.created_at = datetime.now()
        self.is_frozen = False
        self.transactions = []

    def deposit(self, amount) -> Decimal:
        """Deposit funds into the account."""
        amount = Decimal(str(amount))
        if amount <= 0:
            raise InvalidAmountError("Deposit amount must be positive")
        if self.is_frozen:
            raise PermissionError("Cannot deposit to a frozen account")

        self.balance += amount
        self.transactions.append({
            "type": "deposit",
            "amount": amount,
            "timestamp": datetime.now(),
            "balance_after": self.balance,
        })
        return self.balance

    def withdraw(self, amount) -> Decimal:
        """Withdraw funds from the account."""
        amount = Decimal(str(amount))
        if amount <= 0:
            raise InvalidAmountError("Withdrawal amount must be positive")
        if self.is_frozen:
            raise PermissionError("Cannot withdraw from a frozen account")
        if amount > self.balance:
            raise InsufficientFundsError(
                f"Cannot withdraw {amount}: balance is only {self.balance}"
            )

        self.balance -= amount
        self.transactions.append({
            "type": "withdraw",
            "amount": amount,
            "timestamp": datetime.now(),
            "balance_after": self.balance,
        })
        return self.balance

    def freeze(self):
        """Freeze the account (no further transactions allowed)."""
        self.is_frozen = True

    def unfreeze(self):
        """Unfreeze a previously frozen account."""
        self.is_frozen = False

    def get_transaction_history(self, limit: int = None) -> list:
        """Return transaction history, most recent first."""
        history = list(reversed(self.transactions))
        if limit is not None:
            if limit < 0:
                raise ValueError("limit must be non-negative")
            return history[:limit]
        return history
