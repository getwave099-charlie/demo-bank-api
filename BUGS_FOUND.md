# Bugs & Unsafe Patterns Found During Testing

Discovered during the test-coverage initiative for OCC audit compliance.
**No source code was modified** — these are documented for the team to prioritize.

---

## BUG-1: `close_account` and `get_account` raise misleading `CustomerNotFoundError`

**File:** `src/bank.py:69`, `src/bank.py:75`

`close_account()` and `get_account()` raise `CustomerNotFoundError` when an *account* is not found. The error type is semantically incorrect — an `AccountNotFoundError` (or similar) should be used to distinguish missing accounts from missing customers.

**Impact:** Consumers catching `CustomerNotFoundError` cannot reliably distinguish between "customer does not exist" and "account does not exist," making error handling and logging ambiguous.

**Recommended fix:** Introduce an `AccountNotFoundError` exception and use it in `close_account()` and `get_account()`.

---

## BUG-2: `batch_transfer` does not roll back prior successful transfers on failure

**File:** `src/transaction.py:63-73`

When `batch_transfer()` processes a list of transfers and one fails partway through, it raises the exception but does **not** reverse the transfers that already completed. The docstring says "Stops on first failure" — which is accurate — but from a banking-safety perspective this leaves the ledger in a partially committed state with no programmatic way to recover.

**Impact:** If transfer 3 of 5 fails, transfers 1 and 2 are permanent and the caller has no receipt list (the exception propagates). Funds have left the source account with no rollback. This is a data-integrity risk for any batch payment workflow.

**Recommended fix:** Either (a) collect all receipts and return them alongside the error, or (b) implement full rollback of completed transfers on failure — reversing each prior transfer in LIFO order.

---

## BUG-3: No validation of `initial_deposit` in `Bank.open_account`

**File:** `src/bank.py:50`

`open_account()` accepts `initial_deposit` and passes it directly to `Account.__init__()` without any pre-validation via `validate_amount()`. While `Account.__init__` rejects negative values, it does **not** enforce the 2-decimal-place rule or any maximum limit. A caller could open an account with `Decimal("100.12345")`, bypassing the validation utilities.

**Recommended fix:** Call `validate_amount(initial_deposit)` in `open_account()` before forwarding to the `Account` constructor (allowing zero as a special case for no-deposit opens).

---

## BUG-4: `transfer()` does not validate amount via `validate_amount()` before processing

**File:** `src/transaction.py:11-16`

The `transfer()` function converts the amount to `Decimal` and checks `> 0`, but does not enforce the 2-decimal-place rule from `validate_amount()`. A transfer of `Decimal("100.999")` would succeed, creating sub-cent precision in the ledger.

**Recommended fix:** Call `validate_amount(amount)` at the top of `transfer()` to enforce consistent precision rules.

---

## BUG-5: `find_accounts_by_owner` does not guard against non-string input

**File:** `src/bank.py:86-94`

`find_accounts_by_owner()` checks `if not owner_name` but does not check `isinstance(owner_name, str)`. Passing `0` or `False` returns `[]` (falsy shortcut), but passing a non-empty non-string (e.g., `123`) would call `.lower()` on an integer and raise `AttributeError`.

**Recommended fix:** Add `if not isinstance(owner_name, str): return []` at the top of the method, consistent with the validation pattern used elsewhere in the codebase.

---

## BUG-6: Frozen-account check order inconsistency in `transfer()`

**File:** `src/transaction.py:20-21`

`transfer()` checks the frozen state of both accounts *before* the `amount <= 0` check. This means calling `transfer(frozen_src, dst, Decimal("-5"))` raises `TransferError("frozen")` instead of `InvalidAmountError`. While not a crash bug, it produces a misleading error message — the caller is told the account is frozen when the real problem is the invalid amount.

**Recommended fix:** Move the `amount <= 0` check above the frozen-account check so invalid inputs are rejected first, regardless of account state.
