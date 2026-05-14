# Bugs & Unsafe Patterns Discovered During Testing

> Surfaced while writing comprehensive tests for OCC audit compliance.
> **No source code was modified** — these are documented for remediation.

---

## BUG-1: `close_account` raises `CustomerNotFoundError` for missing accounts

- **File:** `src/bank.py:69`
- **Severity:** Medium
- **Description:** `close_account()` raises `CustomerNotFoundError` when the account is not found. However, the error pertains to an _account_, not a _customer_. This semantic mismatch can mislead callers and break error-handling logic that distinguishes customer vs. account lookups.
- **Recommended fix:** Introduce an `AccountNotFoundError` (or reuse a generic `NotFoundError`) and raise it from `close_account` and `get_account`.

---

## BUG-2: `batch_transfer` does not roll back successful transfers on partial failure

- **File:** `src/transaction.py:63-73`
- **Severity:** High
- **Description:** `batch_transfer` iterates through a list of transfers and stops on the first failure. Transfers that already completed before the failure are **not reversed**, leaving the ledger in a partially-settled state. For a banking system, this violates atomicity expectations.
- **Recommended fix:** Wrap the batch in a try/except. On failure, iterate over the completed receipts in reverse and issue compensating transfers. Alternatively, implement a two-phase commit: validate all transfers first, then execute.

---

## BUG-3: Rollback in `transfer()` can fail silently if source account is frozen mid-transfer

- **File:** `src/transaction.py:27-32`
- **Severity:** High
- **Description:** If the deposit to `to_account` fails, the code rolls back by calling `from_account.deposit(amount)`. However, if `from_account` was frozen between the withdrawal and the rollback attempt (e.g., by a concurrent admin action), the rollback `deposit()` would raise `PermissionError`, and the original `TransferError` would be lost. Funds would be debited from the source without crediting either account.
- **Recommended fix:** The rollback should bypass the `is_frozen` guard (e.g., via an internal `_credit()` method) or use a ledger journal that can be reconciled independently of account state.

---

## BUG-4: `get_account` raises `CustomerNotFoundError` for missing accounts

- **File:** `src/bank.py:75-77`
- **Severity:** Low
- **Description:** Same semantic mismatch as BUG-1. `get_account` raises `CustomerNotFoundError("Account ... not found")`.
- **Recommended fix:** Same as BUG-1 — use a dedicated `AccountNotFoundError`.

---

## BUG-5: No duplicate-email or duplicate-phone check in `register_customer`

- **File:** `src/bank.py:26-42`
- **Severity:** Medium
- **Description:** Multiple customers can register with the same email and phone number. In a real KYC flow, this could allow identity duplication or fraud. There is no uniqueness constraint on PII.
- **Recommended fix:** Maintain a secondary index on email (and optionally phone) and reject duplicates at registration time.

---

## BUG-6: `validate_amount` rejects amounts with more than 2 decimal places but source operations do not call it

- **File:** `src/validators.py:27-38` / `src/account.py:34-49`
- **Severity:** Medium
- **Description:** `validate_amount()` enforces a 2-decimal-place rule, but `Account.deposit()` and `Account.withdraw()` never call it. A deposit of `Decimal("100.999")` succeeds without error, bypassing the precision guard.
- **Recommended fix:** Call `validate_amount()` inside `deposit()` and `withdraw()`, or apply rounding/truncation to a canonical 2-decimal representation.

---

## BUG-7: `mask_account_id` produces inconsistent mask length for different ID lengths

- **File:** `src/validators.py:50-54`
- **Severity:** Low
- **Description:** The masking formula `account_id[:3] + "*" * (len(account_id) - 6) + account_id[-3:]` produces 4 asterisks for a 10-char ID and 6 asterisks for a 12-char ID. While functionally correct, the variable-length mask leaks information about the original ID length.
- **Recommended fix:** Use a fixed number of mask characters (e.g., always 4 asterisks) regardless of input length, or always pad/truncate to a standard display length.
