import json

from .matcher import find_matching_claim, provider_matches
from .models import (
    ExpectedClaim,
    ReconciledLine,
    ReconciliationResult,
    RemittanceLine,
)


def load_claims(path: str) -> tuple[list[ExpectedClaim], dict[str, str]]:
    """Load expected claims and provider ID -> provider name mapping."""

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    claims = [
        ExpectedClaim(**claim)
        for claim in data["open_claims"]
    ]

    providers = {
        provider["provider_id"]: provider["name"]
        for provider in data["providers"]
    }

    return claims, providers


def reconcile(
    payments: list[RemittanceLine],
    claims: list[ExpectedClaim],
    providers: dict[str, str],
    bulk_total: float,
) -> ReconciliationResult:

    reconciled_lines = []

    for payment in payments:

        claim, candidates = find_matching_claim(
            payment,
            claims,
        )

        flags: list[str] = []

        # No unique match
        if claim is None:

            if len(candidates) == 0:
                flags.append("UNMATCHED")
            else:
                flags.append("AMBIGUOUS_MATCH")

            reconciled_lines.append(
                ReconciledLine(
                    claim_id=None,
                    patient_name=payment.patient_name,
                    procedure_code=payment.procedure_code,
                    billed_amount=payment.billed_amount,
                    allowed_amount=payment.allowed_amount,
                    insurance_paid=payment.insurance_paid,
                    adjustment=payment.adjustment,
                    patient_balance=payment.patient_responsibility,
                    expected_insurance=None,
                    expected_provider=None,
                    payment_provider=payment.provider,
                    flags=flags,
                    status="DISCREPANCY",
                )
            )

            continue

        # Provider validation
        expected_provider = providers.get(claim.provider_id)

        if expected_provider is None:
            flags.append("UNKNOWN_PROVIDER")

        elif not provider_matches(
            payment.provider,
            expected_provider,
        ):
            flags.append("PROVIDER_MISMATCH")

        # Secondary coverage
        secondary_pending = False

        if claim.has_secondary and payment.notes:
            notes = payment.notes.lower()

            secondary_pending = (
            ("secondary" in notes and "pending" in notes)
            or "primary payment only" in notes
        )

        if secondary_pending:
            flags.append("SECONDARY_PENDING")

        # Allowed / adjustment discrepancy
        if abs(
            payment.billed_amount
            - payment.allowed_amount
        ) > 0.01:
            flags.append("AMOUNT_DISCREPANCY")

        # Insurance amount comparison
        if abs(
            payment.insurance_paid
            - claim.expected_insurance
        ) > 0.01:
            flags.append("INSURANCE_AMOUNT_MISMATCH")

        # Patient balance
        calculated_balance = (
            payment.billed_amount
            - payment.insurance_paid
            - payment.adjustment
        )

        if secondary_pending:
            patient_balance = 0.0
        else:
            patient_balance = max(
                0.0,
                round(calculated_balance, 2),
            )

        status = "CLEAN" if not flags else "WARNING"

        reconciled_lines.append(
            ReconciledLine(
                claim_id=claim.claim_id,
                patient_name=payment.patient_name,
                procedure_code=payment.procedure_code,
                billed_amount=payment.billed_amount,
                allowed_amount=payment.allowed_amount,
                insurance_paid=payment.insurance_paid,
                adjustment=payment.adjustment,
                patient_balance=patient_balance,
                expected_insurance=claim.expected_insurance,
                expected_provider=expected_provider,
                payment_provider=payment.provider,
                flags=flags,
                status=status,
            )
        )

    # Batch reconciliation
    allocated_sum = round(
        sum(payment.insurance_paid for payment in payments),
        2,
    )

    variance = round(
        bulk_total - allocated_sum,
        2,
    )

    batch_status = (
        "RECONCILED"
        if abs(variance) <= 0.01
        else "VARIANCE"
    )

    return ReconciliationResult(
        bulk_total=bulk_total,
        allocated_sum=allocated_sum,
        variance=variance,
        batch_status=batch_status,
        lines=reconciled_lines,
    )