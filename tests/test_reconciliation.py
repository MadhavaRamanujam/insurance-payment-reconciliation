from app.parser import (
    extract_bulk_total,
    parse_clean_csv,
)
from app.reconciliation import (
    load_claims,
    reconcile,
)


def test_bulk_payment_reconciles():
    payments = parse_clean_csv(
        "data/remittance_clean.csv"
    )

    claims, providers = load_claims(
        "data/expected_claims.json"
    )

    bulk_total = extract_bulk_total(
        "data/remittance_clean.csv"
    )

    result = reconcile(
        payments,
        claims,
        providers,
        bulk_total,
    )

    assert result.bulk_total == 1693.00
    assert result.allocated_sum == 1693.00
    assert result.variance == 0.00
    assert result.batch_status == "RECONCILED"


def test_provider_mismatch_is_flagged():
    payments = parse_clean_csv(
        "data/remittance_clean.csv"
    )

    claims, providers = load_claims(
        "data/expected_claims.json"
    )

    result = reconcile(
        payments,
        claims,
        providers,
        1693.00,
    )

    james = next(
        line
        for line in result.lines
        if line.claim_id == "C-1003"
    )

    assert "PROVIDER_MISMATCH" in james.flags


def test_secondary_pending_is_not_patient_balance():
    payments = parse_clean_csv(
        "data/remittance_clean.csv"
    )

    claims, providers = load_claims(
        "data/expected_claims.json"
    )

    result = reconcile(
        payments,
        claims,
        providers,
        1693.00,
    )

    james = next(
        line
        for line in result.lines
        if line.claim_id == "C-1003"
    )

    assert "SECONDARY_PENDING" in james.flags
    assert james.patient_balance == 0.00


def test_adjustment_case_calculates_patient_balance():
    payments = parse_clean_csv(
        "data/remittance_clean.csv"
    )

    claims, providers = load_claims(
        "data/expected_claims.json"
    )

    result = reconcile(
        payments,
        claims,
        providers,
        1693.00,
    )

    aisha = next(
        line
        for line in result.lines
        if line.claim_id == "C-1004"
    )

    assert "AMOUNT_DISCREPANCY" in aisha.flags
    assert aisha.patient_balance == 17.00


from app.parser import parse_messy_remittance


def test_messy_remittance_reconciles_correctly():
    payments, bulk_total = parse_messy_remittance(
        "data/remittance_messy.txt"
    )

    claims, providers = load_claims(
        "data/expected_claims.json"
    )

    result = reconcile(
        payments,
        claims,
        providers,
        bulk_total,
    )

    assert result.bulk_total == 1693.00
    assert result.allocated_sum == 1693.00
    assert result.variance == 0.00
    assert result.batch_status == "RECONCILED"

    james = next(
        line
        for line in result.lines
        if line.claim_id == "C-1003"
    )

    assert "PROVIDER_MISMATCH" in james.flags
    assert "SECONDARY_PENDING" in james.flags
    assert james.patient_balance == 0.00

    aisha = next(
        line
        for line in result.lines
        if line.claim_id == "C-1004"
    )

    assert "AMOUNT_DISCREPANCY" in aisha.flags
    assert aisha.patient_balance == 17.00

