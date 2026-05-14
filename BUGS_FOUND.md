# Bugs & Unsafe Patterns Found During Test Coverage Audit

Discovered while writing comprehensive pytest coverage for OCC audit compliance.
**No source code was modified** — these are documented for engineering follow-up.

---

## 1. `close_account` raises `CustomerNotFoundError` for missing accounts

**File:** `src/bank.py:69`

```python
if account_id not in self.accounts:
    raise CustomerNotFoundError(f"Account {account_id} not found")
```

**Issue:** The method operates on *accounts*, not customers, but raises `CustomerNotFoundError`. This is a semantic bug that will confuse API consumers and make error handling unreliable.

**Recommended Fix:** Introduce a dedicated `AccountNotFoundError` exception class and raise it here (and in `get_account` at line 76, which has the same problem).

---

## 2. `batch_transfer` does not roll back completed transfers on failure

**File:** `src/transaction.py:63-73`

```python
def batch_transfer(from_account: Account, transfers: list) -> list:
    receipts = []
    for item in transfers:
        receipt = transfer(from_account, item["to"], item["amount"])
        receipts.append(receipt)
    return receipts
```

**Issue:** If the 3rd of 5 transfers fails, the first 2 remain applied. The docstring says "Stops on first failure" but there is no rollback of earlier successful transfers. In a banking context, this violates atomicity — the source account loses funds to earlier recipients while later recipients receive nothing.

**Recommended Fix:** Wrap the batch in a try/except that reverses all completed transfers on failure, or return partial receipts with a clear error status so the caller can decide.

---

## 3. `Account.__init__` does not validate account ID format

**File:** `src/account.py:20-21`

```python
if not account_id or not isinstance(account_id, str):
    raise ValueError("account_id must be a non-empty string")
```

**Issue:** The constructor only checks that `account_id` is a non-empty string. It does *not* enforce the 10-12 alphanumeric format that `validate_account_id()` requires. This means `Account` objects can be created with IDs like `"X"` or `"INVALID!@#"` if the caller bypasses `Bank.open_account()`.

**Recommended Fix:** Call `validate_account_id()` inside the constructor, or document that callers are responsible for pre-validation.

---

## 4. `transfer` checks frozen status before amount validation

**File:** `src/transaction.py:18-23`

```python
if from_account.account_id == to_account.account_id:
    raise TransferError("Cannot transfer to the same account")
if from_account.is_frozen or to_account.is_frozen:
    raise TransferError("One or both accounts are frozen")
if amount <= 0:
    raise InvalidAmountError("Transfer amount must be positive")
```

**Issue:** Validation order is inconsistent with `Account.deposit()` and `Account.withdraw()`, which check amount validity *before* frozen status. In `transfer`, a request with amount=-1 to a frozen account will report "accounts are frozen" instead of "invalid amount", which is misleading.

**Recommended Fix:** Move the `amount <= 0` check before the frozen-status check, matching the pattern used in deposit/withdraw.

---

## 5. `get_account` and `close_account` use `CustomerNotFoundError` for account lookups

**File:** `src/bank.py:75-76`

```python
def get_account(self, account_id: str) -> Account:
    if account_id not in self.accounts:
        raise CustomerNotFoundError(f"Account {account_id} not found")
```

**Issue:** Same semantic mismatch as Bug #1. `CustomerNotFoundError` is used for account-related lookups throughout the Bank class, making it impossible for callers to distinguish "customer not found" from "account not found" in error handling.

**Recommended Fix:** Create `AccountNotFoundError` and use it for all account-related lookups.
