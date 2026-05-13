# Bugs & Unsafe Patterns Found During Test Coverage Audit

Discovered during comprehensive test-writing for FSA audit compliance.
**No source code was modified** — these are documented for follow-up remediation.

---

## BUG-1: `close_account` raises wrong exception type

**File:** `src/bank.py:69`

`close_account` raises `CustomerNotFoundError` when the *account* is not found. This is semantically incorrect — the entity being looked up is an account, not a customer. The same misuse occurs in `get_account` at `src/bank.py:76`.

**Impact:** Callers catching `CustomerNotFoundError` for customer-specific logic will inadvertently also catch account-not-found conditions, masking bugs.

**Recommended fix:** Introduce `AccountNotFoundError` and use it in `close_account` and `get_account`.

---

## BUG-2: `batch_transfer` does not roll back prior successful transfers on failure

**File:** `src/transaction.py:63-73`

The `batch_transfer` function processes transfers sequentially and stops on the first failure, but any previously completed transfers in the batch are **not rolled back**. The docstring says "Stops on first failure" (which is accurate), but for a banking system this leaves the system in a partially-applied state.

**Impact:** In a production scenario, a batch of 5 transfers where #3 fails would leave transfers #1 and #2 committed while #3–#5 are unapplied, creating an inconsistent ledger state that is difficult to reconcile.

**Recommended fix:** Collect completed receipts and reverse them (via counter-transfers) in a `try/except` wrapper, or implement proper two-phase commit logic.

---

## BUG-3: `transfer` rollback can silently fail

**File:** `src/transaction.py:31`

When a deposit into the target account fails, the code attempts to roll back by re-depositing into the source account. However, if the source account was frozen between the withdrawal and the rollback attempt (possible in concurrent environments, or if freeze logic is triggered by an event), the rollback `from_account.deposit(amount)` would raise `PermissionError` — and the original `TransferError` would be lost, leaving the source account debited without credit.

**Impact:** Potential fund loss in edge cases involving concurrent operations.

**Recommended fix:** Wrap the rollback in its own `try/except` and raise a critical/unrecoverable error if the rollback itself fails.

---

## BUG-4: No upper-bound validation on monetary amounts

**File:** `src/validators.py:27-38`

`validate_amount` accepts arbitrarily large values (e.g., `999_999_999_999_999.99`). There is no maximum transaction limit enforced at the validation layer. While business limits may be enforced elsewhere, the validator gives a false sense of input safety.

**Impact:** Risk of integer/precision overflow or abuse if amounts flow unchecked into downstream systems (e.g., wire transfer interfaces).

**Recommended fix:** Add a configurable `MAX_AMOUNT` constant and reject values exceeding it.

---

## BUG-5: `find_accounts_by_owner` crashes on `None` input (defensive but fragile)

**File:** `src/bank.py:88`

The method returns `[]` for falsy `owner_name` (including `None`), which is correct. However, the type hint on the parameter is `str`, yet no `isinstance` check is performed. If a caller passes a non-string truthy value (e.g., an integer), `owner_name.lower()` on line 90 would raise `AttributeError`.

**Impact:** Low — unlikely in typed codebases, but violates defensive-programming standards expected by FSA auditors.

**Recommended fix:** Add `if not isinstance(owner_name, str): return []` guard.

---

## BUG-6: `validate_phone` strips spaces and hyphens but regex doesn't account for it transparently

**File:** `src/validators.py:23`

The `cleaned` variable strips spaces and hyphens before matching, which means `"03-1234-5678"` is accepted. However, the `+` prefix check in the regex only allows it at the start of the *cleaned* string. A phone like `"+ 81312345678"` (space after `+`) would become `"+81312345678"` and pass — but the original value contains an odd format that should arguably be rejected.

**Impact:** Minor — permissive rather than strict, but could mask data-quality issues in customer records.

**Recommended fix:** Validate the `+` prefix position before stripping separators, or normalize and store the cleaned value.

---

## BUG-7: `validate_amount` crashes on `NaN` and `Infinity` float inputs

**File:** `src/validators.py:27-38`

Passing `float("nan")` causes `Decimal("nan") <= 0` to raise `InvalidOperation` (NaN comparisons are undefined). Passing `float("inf")` causes `Decimal("Infinity").as_tuple().exponent` to return the string `'n'`, and `'n' < -2` raises `TypeError`.

Both should return `False` since NaN and Infinity are not valid monetary amounts.

**Impact:** Any upstream code passing unchecked float values into `validate_amount` will get an unhandled exception instead of a clean `False`.

**Recommended fix:** Add an early check for special float values, or catch `TypeError`/`InvalidOperation` in the existing `except` block.

---

*Document generated during test coverage improvement session. See the accompanying PR for the full test suite.*
