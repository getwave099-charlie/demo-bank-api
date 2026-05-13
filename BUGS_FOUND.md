# Bugs & Unsafe Patterns Discovered During Testing

> Identified while writing comprehensive test coverage for the OCC audit.
> **No source code was modified** — these are documented for the engineering team to triage.

---

## BUG-1: Wrong exception type for account-not-found in `close_account` and `get_account`

**File:** `src/bank.py:69`, `src/bank.py:76`

`close_account()` and `get_account()` raise `CustomerNotFoundError` when the *account* is not found. This is semantically incorrect — the caller is looking up an account, not a customer. It may mislead error-handling code that distinguishes between customer and account lookups.

**Recommended fix:** Introduce an `AccountNotFoundError` (or reuse a general `NotFoundError`) and raise it in `close_account` and `get_account`.

---

## BUG-2: `batch_transfer` has no rollback for already-completed transfers

**File:** `src/transaction.py:63-74`

When a batch transfer fails partway through (e.g., the third of five transfers raises `InsufficientFundsError`), the first two transfers have already been committed. The function propagates the exception without rolling back the successful transfers.

The docstring states *"Stops on first failure"*, which is accurate, but in a banking context this creates a **partial execution** problem — funds have moved for some recipients but not others, leaving the ledger in an inconsistent state.

**Recommended fix:** Wrap the batch in a try/except that reverses all completed transfers on failure, or return a result object that clearly indicates partial success so upstream code can handle it.

---

## BUG-3: Frozen-account check in `transfer` is redundant with `withdraw`/`deposit`

**File:** `src/transaction.py:20-21`

`transfer()` explicitly checks `is_frozen` on both accounts before calling `withdraw()` and `deposit()`, which already raise `PermissionError` on frozen accounts. The pre-check raises `TransferError` instead, so callers see different exception types depending on timing. This is not a correctness bug, but the dual check creates ambiguity about which exception to catch.

**Recommended fix:** Either remove the pre-check and let the account methods enforce the rule (and convert `PermissionError` to `TransferError`), or remove the frozen-account check from `withdraw`/`deposit` if transfers are the only entry point. Choose one source of truth.

---

## BUG-4: `validate_amount` is defined but never used in any transaction or account flow

**File:** `src/validators.py:27-38`

`validate_amount()` enforces positive values and ≤ 2 decimal places, but no code in `account.py`, `bank.py`, or `transaction.py` calls it. This means amounts with 3+ decimal places (e.g., `$10.001`) are accepted by deposits, withdrawals, and transfers even though a validator exists to reject them.

**Recommended fix:** Call `validate_amount()` at the entry point of `deposit()`, `withdraw()`, and `transfer()` — or in the `Bank.open_account()` initial-deposit path — to enforce precision rules consistently.

---

## BUG-5: `mask_account_id` produces incorrect output for odd-length IDs

**File:** `src/validators.py:54`

The masking formula is `account_id[:3] + "*" * (len - 6) + account_id[-3:]`. For a 10-character ID this yields 3 + 4 + 3 = 10 characters (correct). For an 11-character ID it yields 3 + 5 + 3 = 11 (correct). However, the function relies on the assumption that `len >= 6`. While `validate_account_id` enforces 10-12 characters, a future change to the minimum length could produce a zero-or-negative star count.

**Recommended fix:** Add a guard `if len(account_id) < 6: raise ValueError(...)` or change the formula to be safe for short inputs.

---

## Summary

| ID | Severity | File | Description |
|----|----------|------|-------------|
| BUG-1 | Medium | `bank.py:69,76` | Wrong exception type for missing accounts |
| BUG-2 | **High** | `transaction.py:63-74` | No batch rollback — partial execution risk |
| BUG-3 | Low | `transaction.py:20-21` | Redundant frozen-account checks, inconsistent exceptions |
| BUG-4 | Medium | `validators.py:27-38` | `validate_amount` defined but never called |
| BUG-5 | Low | `validators.py:54` | Masking formula fragile for future length changes |
