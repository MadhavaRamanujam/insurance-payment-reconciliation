import json

from app.matcher import find_matching_claim
from app.models import ExpectedClaim
from app.parser import parse_clean_csv


def load_test_claims():
    with open("data/expected_claims.json", "r") as f:
        data = json.load(f)

    return [
        ExpectedClaim(**claim)
        for claim in data["open_claims"]
    ]


def test_all_clean_remittance_lines_match():
    claims = load_test_claims()
    payments = parse_clean_csv("data/remittance_clean.csv")

    assert len(payments) == 5

    for payment in payments:
        claim, candidates = find_matching_claim(
            payment,
            claims,
        )

        assert claim is not None
        assert len(candidates) == 1


def test_james_matches_despite_provider_mismatch():
    claims = load_test_claims()
    payments = parse_clean_csv("data/remittance_clean.csv")

    james = next(
        payment
        for payment in payments
        if "James" in payment.patient_name
    )

    claim, _ = find_matching_claim(james, claims)

    assert claim is not None
    assert claim.claim_id == "C-1003"