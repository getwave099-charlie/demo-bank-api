# Bugs & Unsafe Patterns Found During Testing

> Identified during comprehensive test-coverage effort. **No source code was modified.**

---

## BUG-1: `batch_transfer` does not roll back completed transfers on failure

**File:** `src/transaction.py:63-73`

The docstring states *"Stops on first failure"*, but when a later transfer in the batch raises an exception, all previously completed transfers remain committed. There is no rollback mechanism for the partial batch.

**Impact:** A batch of five transfers where the third fails leaves the first two debited from the source account with no recovery path. This violates atomicity expectations for batch financial operations.

**Recommended fix:** Wrap the batch in a try/except that reverses each completed transfer on failure, or return a partial-results list alongside the error so the caller can decide on compensation.

---

## BUG-2: `close_account` raises `CustomerNotFoundError` for missing accounts

**File:** `src/bank.py:68-69`

When an account ID is not found, `close_account` raises `CustomerNotFoundError` with the message *"Account {account_id} not found"*. This is semantically incorrect — the entity being looked up is an **account**, not a customer. The same issue exists in `get_account` (`src/bank.py:75-76`).

**Impact:** Callers catching `CustomerNotFoundError` may confuse account-not-found with customer-not-found scenarios, leading to misleading error handling and log messages.

**Recommended fix:** Introduce an `AccountNotFoundError` (or reuse a generic `NotFoundError`) and raise it from `close_account` and `get_account`.

---

## BUG-3: Transfer rollback can fail silently if source account is frozen mid-operation

**File:** `src/transaction.py:27-32`

The rollback path (`from_account.deposit(amount)`) assumes the source account is still in a depositable state. If the account is frozen between the withdrawal and the failed deposit attempt on the destination, the rollback deposit will raise `PermissionError`, leaving the source account debited without the funds reaching either account.

**Impact:** In a concurrent or event-driven environment, an administrative freeze during an in-flight transfer could cause fund loss with no compensating action.

**Recommended fix:** The rollback should bypass the frozen check (e.g., via an internal `_credit` method), or the transfer should acquire a lock on both accounts for the duration of the operation.

---

## BUG-4: No upper-bound validation on monetary amounts

**File:** `src/account.py:34-49`, `src/account.py:51-70`

`deposit()` and `withdraw()` accept arbitrarily large amounts (e.g., `Decimal("999999999999999999")`). While `validators.py` provides `validate_amount()`, it is never called inside the Account model itself.

**Impact:** Without an enforced ceiling, a single erroneous API call could create an unrealistic balance, complicating reconciliation and audit trails.

**Recommended fix:** Call `validate_amount()` inside `deposit()` and `withdraw()`, or enforce a configurable per-transaction limit.

---

## BUG-5: `validate_amount` rejects amounts with more than 2 decimal places but source code accepts them

**File:** `src/validators.py:27-38` vs. `src/account.py:34-49`

`validate_amount()` correctly rejects values like `10.123`, but `Account.deposit()` and `Account.withdraw()` never invoke it. This means the validation function exists but is not enforced at the point of use, creating a false sense of safety.

**Impact:** Amounts with excessive decimal precision (e.g., `0.001`) can enter the ledger, potentially causing rounding discrepancies in downstream reporting.

**Recommended fix:** Integrate `validate_amount()` into the Account deposit/withdraw flow, or enforce precision at the API boundary.
