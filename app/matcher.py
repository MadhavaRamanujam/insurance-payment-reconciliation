from .models import ExpectedClaim, RemittanceLine
from .parser import normalize_name, normalize_provider


def find_matching_claim(
    payment: RemittanceLine,
    claims: list[ExpectedClaim],
) -> tuple[ExpectedClaim | None, list[ExpectedClaim]]:
    """
    Match a payment to an expected claim using:
    patient name + date of service + procedure code.

    Provider is intentionally excluded from matching because a
    provider mismatch is itself an edge case we need to detect.
    """

    payment_name = normalize_name(payment.patient_name)
    payment_procedure = payment.procedure_code.strip().upper()

    candidates = [
        claim
        for claim in claims
        if (
            normalize_name(claim.patient_name) == payment_name
            and claim.date_of_service == payment.date_of_service
            and claim.procedure_code.strip().upper() == payment_procedure
        )
    ]

    if len(candidates) == 1:
        return candidates[0], candidates

    return None, candidates


def provider_matches(
    payment_provider: str,
    expected_provider_name: str,
) -> bool:
    """Compare normalized provider names."""

    return (
        normalize_provider(payment_provider)
        == normalize_provider(expected_provider_name)
    )


def get_provider_name(
    provider_id: str,
    providers: list[dict],
) -> str | None:
    """Resolve provider ID from the claims ledger."""

    for provider in providers:
        if provider["provider_id"] == provider_id:
            return provider["name"]

    return None