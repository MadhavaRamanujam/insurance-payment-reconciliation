# Insurance Payment Reconciliation

A small prototype for reconciling a bulk insurance payment against the
claims that the clinic expected to receive.

The prototype uses the provided files in `data/` and supports both the
clean CSV remittance and the messy text remittance.

## What it does

The application:

- reads the expected claims from `expected_claims.json`
- parses the clean CSV remittance
- parses the messy text remittance
- matches payment lines to claims using patient, date of service and
  procedure code
- normalizes patient names so different formats can still match
- checks whether the payment provider matches the expected provider
- calculates the remaining patient balance
- handles secondary insurance that is still pending
- flags billed/allowed amount differences
- checks that the individual payments add up to the bulk payment
- exposes the result through a small FastAPI API
- displays the results in a simple review table

## How matching works

There is no claim ID in the remittance, so I used:

`patient name + date of service + procedure code`

as the matching fields.

Patient names are normalized before matching. For example:

`O'Brien, James`

and

`James O'Brien`

should refer to the same person.

I did not include the provider in the matching key. This is intentional
because a provider mismatch is one of the cases that needs to be
identified. Once a claim is matched, the payment provider is compared
with the provider from the expected claims file.

If a payment cannot be uniquely matched, it is flagged instead of
guessing.

## Cases handled

### Provider mismatch

A payment can match a claim correctly while still being credited to
the wrong provider.

This is flagged as:

`PROVIDER_MISMATCH`

### Secondary payment pending

For a claim with secondary coverage, if the remittance indicates that
the primary payment was received but the secondary claim is still
pending, I don't treat the remaining amount as a patient balance yet.

The line is flagged as:

`SECONDARY_PENDING`

### Amount discrepancy

If the billed amount and allowed amount are different, the line is
flagged as:

`AMOUNT_DISCREPANCY`

The normal patient balance calculation is:

`billed - insurance paid - adjustment`

For the secondary-pending case, the patient balance is kept at zero.

### Bulk payment

The individual insurance payments are summed and compared with the
bulk payment total from the remittance.

For the provided data:

- Bulk total: $1,693
- Allocated: $1,693
- Variance: $0

