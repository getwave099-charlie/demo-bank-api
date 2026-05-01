"""Main bank service - orchestrates accounts and customers."""
import uuid
from decimal import Decimal
from .account import Account
from .validators import validate_email, validate_phone, validate_account_id


class CustomerNotFoundError(Exception):
    pass


class DuplicateAccountError(Exception):
    pass


class Bank:
    """Simple in-memory bank service."""

    def __init__(self, name: str):
        if not name or not isinstance(name, str):
            raise ValueError("Bank name must be a non-empty string")
        self.name = name
        self.customers = {}  # customer_id -> customer_info
        self.accounts = {}   # account_id -> Account

    def register_customer(self, name: str, email: str, phone: str) -> str:
        """Register a new customer. Returns customer_id."""
        if not name or not isinstance(name, str):
            raise ValueError("Customer name is required")
        if not validate_email(email):
            raise ValueError(f"Invalid email: {email}")
        if not validate_phone(phone):
            raise ValueError(f"Invalid phone: {phone}")

        customer_id = str(uuid.uuid4())
        self.customers[customer_id] = {
            "name": name,
            "email": email,
            "phone": phone,
            "kyc_verified": False,
        }
        return customer_id

    def verify_kyc(self, customer_id: str):
        """Mark customer's KYC as verified."""
        if customer_id not in self.customers:
            raise CustomerNotFoundError(f"Customer {customer_id} not found")
        self.customers[customer_id]["kyc_verified"] = True

    def open_account(self, customer_id: str, account_id: str, initial_deposit=Decimal("0")) -> Account:
        """Open a new account for an existing customer."""
        if customer_id not in self.customers:
            raise CustomerNotFoundError(f"Customer {customer_id} not found")
        if not self.customers[customer_id]["kyc_verified"]:
            raise PermissionError("Customer must complete KYC before opening an account")
        if not validate_account_id(account_id):
            raise ValueError(f"Invalid account ID format: {account_id}")
        if account_id in self.accounts:
            raise DuplicateAccountError(f"Account {account_id} already exists")

        owner_name = self.customers[customer_id]["name"]
        account = Account(account_id, owner_name, initial_deposit)
        self.accounts[account_id] = account
        return account

    def close_account(self, account_id: str):
        """Close an account if balance is zero."""
        if account_id not in self.accounts:
            raise CustomerNotFoundError(f"Account {account_id} not found")
        if self.accounts[account_id].balance != 0:
            raise PermissionError("Account must have zero balance before closing")
        del self.accounts[account_id]

    def get_account(self, account_id: str) -> Account:
        if account_id not in self.accounts:
            raise CustomerNotFoundError(f"Account {account_id} not found")
        return self.accounts[account_id]

    def total_deposits(self) -> Decimal:
        """Sum of balances across all accounts."""
        total = Decimal("0")
        for acc in self.accounts.values():
            total += acc.balance
        return total

    def find_accounts_by_owner(self, owner_name: str) -> list:
        """Return all accounts whose owner_name matches (case-insensitive)."""
        if not owner_name:
            return []
        owner_lower = owner_name.lower()
        return [
            acc for acc in self.accounts.values()
            if acc.owner_name.lower() == owner_lower
        ]
