"""Input validation utilities."""
import re
from decimal import Decimal, InvalidOperation


EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
PHONE_REGEX = re.compile(r"^\+?[0-9]{10,15}$")


def validate_email(email: str) -> bool:
    """Check if email format is valid."""
    if not email or not isinstance(email, str):
        return False
    if len(email) > 254:
        return False
    return bool(EMAIL_REGEX.match(email))


def validate_phone(phone: str) -> bool:
    """Check if phone number format is valid (E.164-ish)."""
    if not phone or not isinstance(phone, str):
        return False
    cleaned = phone.replace(" ", "").replace("-", "")
    return bool(PHONE_REGEX.match(cleaned))


def validate_amount(amount) -> bool:
    """Check if amount is a positive number with at most 2 decimal places."""
    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError, ArithmeticError):
        return False
    if amount <= 0:
        return False
    # Reject more than 2 decimal places
    if amount.as_tuple().exponent < -2:
        return False
    return True


def validate_account_id(account_id: str) -> bool:
    """Account IDs must be 10-12 alphanumeric characters."""
    if not account_id or not isinstance(account_id, str):
        return False
    if len(account_id) < 10 or len(account_id) > 12:
        return False
    return account_id.isalnum()


def mask_account_id(account_id: str) -> str:
    """Return a masked version of the account ID for safe display, e.g. ACC*****567."""
    if not validate_account_id(account_id):
        raise ValueError("Invalid account_id passed to mask_account_id")
    return account_id[:3] + "*" * (len(account_id) - 6) + account_id[-3:]
