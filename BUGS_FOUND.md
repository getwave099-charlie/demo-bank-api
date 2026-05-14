# Bugs & Unsafe Patterns Found During Testing

> Discovered while writing comprehensive test coverage for OCC audit compliance.
> **No source code was modified** — these are documented for follow-up remediation.

---

## BUG-1: Wrong exception type for account-not-found in `close_account` and `get_account`

- **File:** `src/bank.py:69` (`close_account`) and `src/bank.py:76` (`get_account`)
- **Severity:** Medium
- **Description:** Both methods raise `CustomerNotFoundError` when an *account* is not found. The exception name is semantically misleading — callers catching `CustomerNotFoundError` may conflate missing customers with missing accounts.
- **Recommended fix:** Introduce a dedicated `AccountNotFoundError` (or reuse a generic `NotFoundError`) for account lookups. Update `close_account` and `get_account` to raise the correct type.

---

## BUG-2: `batch_transfer` does not roll back completed transfers on partial failure

- **File:** `src/transaction.py:63-73`
- **Severity:** High (financial integrity risk)
- **Description:** The docstring states "Stops on first failure," but when a mid-batch transfer raises an exception, all previously completed transfers remain committed. This leaves the ledger in an inconsistent state — funds have been moved for some recipients but not others, with no compensating entries.
- **Recommended fix:** Wrap the batch loop in a try/except that issues compensating (reverse) transfers for all previously successful items, or implement a two-phase commit pattern. At minimum, return partial receipts alongside the error so callers know which transfers succeeded.

---

## BUG-3: Validation ordering in `transfer` may mask input errors

- **File:** `src/transaction.py:18-23`
- **Severity:** Low
- **Description:** The same-account check (line 18) and frozen-account check (line 20) both run *before* the amount-validity check (line 22). If a caller passes a negative amount to the same account, the error message says "Cannot transfer to the same account" rather than "Transfer amount must be positive." In banking APIs, input validation should precede business-logic guards so clients receive the most actionable error first.
- **Recommended fix:** Move the `amount <= 0` check above the same-account and frozen-account checks.

---

## BUG-4: `close_account` and `get_account` error messages reference "Account" but raise `CustomerNotFoundError`

- **File:** `src/bank.py:69`, `src/bank.py:76`
- **Severity:** Low (UX / API contract)
- **Description:** The error message string correctly says `"Account {account_id} not found"` but the exception class is `CustomerNotFoundError`. API consumers deserializing error types will receive contradictory signals.
- **Recommended fix:** Same as BUG-1 — use a distinct exception class for account lookups.

---

## UNSAFE-1: No upper-bound validation on monetary amounts

- **File:** `src/account.py:34` (`deposit`), `src/account.py:51` (`withdraw`), `src/transaction.py:11` (`transfer`)
- **Severity:** Medium (operational risk)
- **Description:** There is no maximum amount guard on deposits, withdrawals, or transfers. A single API call could deposit `Decimal("999999999999999")` into an account. Production banking systems typically enforce per-transaction and daily limits.
- **Recommended fix:** Add configurable per-transaction limits (e.g., `MAX_SINGLE_TRANSACTION = Decimal("1000000")`) and reject amounts exceeding them.

---

## UNSAFE-2: `transfer` rollback adds visible entries to transaction history

- **File:** `src/transaction.py:26-32`
- **Severity:** Low (audit trail clarity)
- **Description:** When a transfer's deposit leg fails, the rollback calls `from_account.deposit(amount)`, which appends a regular "deposit" entry to the transaction history. The audit trail then shows a withdrawal followed by an unexplained deposit, with no indication that a rollback occurred. This could confuse compliance reviewers.
- **Recommended fix:** Tag rollback transactions with a distinct type (e.g., `"rollback_deposit"`) or add a `reason` field to the transaction dict.
