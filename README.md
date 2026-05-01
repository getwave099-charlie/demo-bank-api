# demo-bank-api

A small demo banking application used for showcasing AI-driven test coverage improvements.

## Features
- Customer registration and KYC verification
- Account opening, deposits, withdrawals
- Account-to-account transfers (domestic and international)
- Input validation (email, phone, amounts, account IDs)

## Tech stack
- Python 3.11+
- pytest for testing
- pytest-cov for coverage measurement

## Setup
```bash
pip install -r requirements.txt
```

## Running tests with coverage
```bash
pytest --cov=src --cov-report=term-missing
```

## Current state
Test coverage is intentionally limited (~25%). Many edge cases, error paths, and business rules in `src/transaction.py`, `src/validators.py`, and `src/bank.py` are not yet covered.
