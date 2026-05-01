# Bugs & Unsafe Patterns Found During Test Coverage Audit

## 1. Wrong Exception Type in `close_account` (Semantic Bug)

- **File:** `src/bank.py:69`
- **Issue:** `close_account` raises `CustomerNotFoundError` when a non-existent *account* ID is passed. The error semantically describes a missing customer, not a missing account.
- **Impact:** Client code catching `CustomerNotFoundError` would conflate account-level and customer-level lookup failures, making error handling unreliable.
- **Recommended Fix:** Introduce a dedicated `AccountNotFoundError` (or rename the existing exception) and use it in `close_account` and `get_account`.

## 2. `batch_transfer` Does Not Roll Back Completed Transfers on Failure

- **File:** `src/transaction.py:63-73`
- **Issue:** The `batch_transfer` function processes transfers sequentially and stops on the first failure, but it does **not** reverse any transfers that already succeeded. For example, if transfers 1 and 2 succeed but transfer 3 fails, the sender's balance has already been debited for transfers 1 and 2 with no automatic rollback.
- **Impact:** This violates atomicity expectations for batch operations. In a production banking system, partial execution of a batch could leave account balances in an inconsistent state that requires manual intervention.
- **Recommended Fix:** Track completed transfers and roll them back in reverse order if any transfer in the batch fails. Alternatively, pre-validate all transfers (e.g., check total amount against balance) before executing any of them.

## 3. `get_account` Raises `CustomerNotFoundError` for Missing Accounts

- **File:** `src/bank.py:75-77`
- **Issue:** Same semantic mismatch as Bug #1 — `get_account` raises `CustomerNotFoundError` for a missing account.
- **Recommended Fix:** Use a dedicated account-scoped exception.

## 4. Redundant `Decimal` Conversion in `Account.__init__`

- **File:** `src/account.py:24,29`
- **Issue:** `initial_balance` is converted via `Decimal(str(initial_balance))` twice — once for the negativity check (line 24) and once to assign to `self.balance` (line 29). If `initial_balance` is already a `Decimal`, wrapping it through `str()` and back is unnecessary and could introduce subtle precision differences with certain float inputs.
- **Impact:** Low risk for correctness, but adds unnecessary overhead and inconsistency.
- **Recommended Fix:** Convert once at the top of `__init__` and reuse the converted value:
  ```python
  balance = Decimal(str(initial_balance))
  if balance < 0:
      raise InvalidAmountError(...)
  self.balance = balance
  ```

## 5. No Upper-Bound Validation on Deposit / Withdrawal Amounts

- **File:** `src/account.py:34-49, 51-70`
- **Issue:** `deposit()` and `withdraw()` accept arbitrarily large amounts (e.g., `Decimal("999999999999999999")`). Production banking systems typically enforce per-transaction and daily limits.
- **Impact:** Without transaction limits, a single API call could move unrealistically large sums — a risk for fraud detection and regulatory compliance.
- **Recommended Fix:** Add configurable per-transaction and daily cumulative limits, enforced before balance mutation.

## 6. Transfer Fee Is Not Deducted During `transfer()`

- **File:** `src/transaction.py:11-39, 42-60`
- **Issue:** `calculate_transfer_fee` exists but is never called inside `transfer()`. The sender is not charged the applicable fee during a transfer.
- **Impact:** If the system is intended to charge fees, the current implementation silently skips them — resulting in lost revenue and an inaccurate ledger.
- **Recommended Fix:** Call `calculate_transfer_fee` within `transfer()` and debit the fee from the sender (or add it as a separate line item in the receipt).
