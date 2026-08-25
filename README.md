# Insurance Payment Reconciliation

# Overview

A small prototype that reconciles a bulk insurance remittance against
expected claims from a mock PMS ledger.

The system supports both the provided clean CSV remittance and the
provided messy text remittance.

# Features

- Parses clean CSV remittance data
- Parses messy free-text remittance data
- Normalizes patient names and dates
- Matches payments to expected claims using:
  - patient name
  - date of service
  - procedure code
- Detects provider mismatches
- Detects amount/allowed/adjustment discrepancies
- Handles secondary coverage pending
- Calculates patient responsibility
- Reconciles allocated payments against the bulk payment total
- Returns structured JSON through FastAPI
- Provides a minimal browser-based review table
- Includes unit and end-to-end tests

# Matching Logic

Payment lines are matched to expected claims using normalized:

1. Patient name
2. Date of service
3. Procedure code

Provider is intentionally not part of the initial matching key.
This allows provider mismatches to be detected after the claim has
been matched.

If there is no unique match, the payment is flagged rather than
silently assigned.

# Edge Cases

# Provider mismatch

The payment provider is compared against the provider expected by
the ledger after matching.

A mismatch produces:

`PROVIDER_MISMATCH`

# Secondary pending

If the claim has secondary coverage and the remittance indicates
that primary payment has been received while secondary coverage is
still pending, the remaining amount is not treated as a current
patient balance.

The line receives:

`SECONDARY_PENDING`

and the calculated patient balance is zero.

### Amount discrepancy

When billed and allowed amounts differ, the line receives:

`AMOUNT_DISCREPANCY`

The patient balance is calculated as:

billed - insurance paid - adjustment

unless secondary coverage is pending.

# Bulk reconciliation

The allocated insurance payments are summed and compared with the
stated bulk payment total.

Variance:

bulk total - allocated payment sum

The supplied batch reconciles to a variance of $0.00.

# Unfamiliar Library / Technique

I used Pydantic models for structured validation of expected claims,
remittance lines, and reconciliation results.

Learning time: approximately [ACTUAL TIME] minutes.

I used Pydantic to make the data passed between parsing, matching,
reconciliation, and the API explicit and validated.

# Testing

The test suite covers:

- Clean remittance matching
- Name normalization
- Provider mismatch
- Secondary-pending handling
- Adjustment calculation
- Messy remittance parsing
- Bulk payment reconciliation
- End-to-end messy remittance reconciliation

Run:

`python -m pytest -v`

# Running Locally

Create and activate a virtual environment:

`python3 -m venv .venv`

`source .venv/bin/activate`

Install dependencies:

`pip install -r requirements.txt`

Start the application:

`python -m uvicorn app.main:app --reload`

Open:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

# Timebox Reflection

Total exercise time: approximately 3 hours.

The core reconciliation logic, parsing, matching, edge-case handling,
tests, API, and minimal review UI were prioritized.

With more time I would:

- Add more robust parsing for additional remittance formats
- Add configurable matching confidence and ambiguity handling
- Add more comprehensive malformed-data tests
- Add richer UI filtering and review workflows
- Add persistence and audit history
- Add stronger API-level validation and error reporting

# Deliberately Cut

To stay within the timebox, I deliberately did not implement:

- Authentication
- Database persistence
- Upload workflows
- Approval/posting workflows
- Advanced UI styling
- Search/filter functionality
- Production deployment infrastructure

The focus was kept on correct reconciliation logic, robust parsing,
edge-case detection, testing, and a minimal review interface.