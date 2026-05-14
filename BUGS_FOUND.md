# Bugs & Unsafe Patterns Found During Testing

This document catalogues issues discovered while writing comprehensive test coverage for the core banking modules. **No source code was modified**—these are recommendations for follow-up remediation.

---

## 1. Wrong Exception Type for Missing Accounts

**File:** `src/bank.py:69` (`close_account`) and `src/bank.py:76` (`get_account`)

Both `close_account` and `get_account` raise `CustomerNotFoundError` when an *account* is not found. This is semantically incorrect—the entity being looked up is an account, not a customer.

**Impact:** Callers catching `CustomerNotFoundError` cannot distinguish between a missing customer and a missing account, which could lead to misleading error messages or incorrect error-handling logic.

**Recommended fix:** Introduce an `AccountNotFoundError` exception and raise it in `close_account` and `get_account` when the account ID is not in `self.accounts`.

---

## 2. `batch_transfer` Does Not Roll Back Completed Transfers on Failure

**File:** `src/transaction.py:63-74`

The docstring says the function "stops on first failure," but transfers that already succeeded before the failure are **not** reversed. If transfer #3 in a batch of 5 fails, transfers #1 and #2 remain committed while the caller receives an exception with no indication of which transfers succeeded.

**Impact:** In a banking context this creates an inconsistent ledger state—partial batch execution with no audit trail of what completed. The caller loses the `receipts` list accumulated before the exception.

**Recommended fix:**
- Wrap the loop in a try/except that catches the failure, then reverses all previously completed transfers before re-raising.
- Alternatively, return both `receipts` and the error so the caller can decide how to handle partial completion.

---

## 3. No Concurrency Protection on Account Balance

**File:** `src/account.py:34-70`

`deposit()` and `withdraw()` read and write `self.balance` without any locking mechanism. In a multi-threaded or async environment, concurrent operations on the same account could produce race conditions (e.g., two simultaneous withdrawals both pass the balance check and overdraw the account).

**Impact:** Potential for balance corruption in any deployment that handles concurrent requests against the same account.

**Recommended fix:** Add a threading lock per account or use database-level row locking when this code is backed by a persistent store.

---

## 4. `transfer()` Pre-Check / Withdraw Race Condition on Frozen Status

**File:** `src/transaction.py:20-26`

`transfer()` checks `is_frozen` on both accounts (line 20-21), then calls `from_account.withdraw()` (line 26), which also checks `is_frozen` internally. If the account is frozen between the pre-check and the `withdraw()` call, the withdraw's own guard catches it—but the error raised would be a generic `PermissionError` from `Account.withdraw` rather than the more descriptive `TransferError("One or both accounts are frozen")`.

**Impact:** Low in a single-threaded context, but the inconsistent error types could confuse callers in a concurrent environment.

**Recommended fix:** Either remove the redundant pre-check and let `withdraw`/`deposit` handle frozen guards (adjusting the error type), or add locking so the check-then-act is atomic.

---

## 5. No Maximum Transfer or Deposit Limit

**File:** `src/account.py:34`, `src/transaction.py:11`

Neither `deposit()` nor `transfer()` enforce a maximum transaction amount. A caller can deposit or transfer arbitrarily large sums (e.g., `Decimal("99999999999999999999")`).

**Impact:** In a production banking system, the absence of upper-bound validation could allow erroneous or fraudulent transactions to pass through without regulatory checks.

**Recommended fix:** Add configurable per-transaction and daily cumulative limits, enforced at the account or bank service level.

---

## 6. `validate_amount` Is Not Used Consistently

**File:** `src/validators.py:27-38`

`validate_amount()` enforces positive values with at most 2 decimal places, but it is **never called** by `Account.deposit()`, `Account.withdraw()`, or `transfer()`. Those methods perform their own ad-hoc amount validation (checking `<= 0` only), allowing amounts with excessive decimal precision (e.g., `Decimal("10.12345")`) to be processed.

**Impact:** Financial amounts with more than 2 decimal places bypass the precision guard, potentially causing rounding discrepancies in downstream accounting.

**Recommended fix:** Call `validate_amount()` at the entry points of `deposit()`, `withdraw()`, and `transfer()` to enforce consistent precision rules.
