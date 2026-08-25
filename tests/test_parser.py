from app.parser import parse_messy_remittance


def test_messy_remittance_parses_all_lines():
    lines, bulk_total = parse_messy_remittance(
        "data/remittance_messy.txt"
    )

    assert len(lines) == 5
    assert bulk_total == 1693.00


def test_messy_remittance_preserves_secondary_note():
    lines, _ = parse_messy_remittance(
        "data/remittance_messy.txt"
    )

    james = next(
        line
        for line in lines
        if "James" in line.patient_name
    )

    assert james.procedure_code == "D0220"
    assert james.insurance_paid == 300.00
    assert james.notes is not None
    assert "secondary" in james.notes.lower()
    assert "pending" in james.notes.lower()


def test_messy_name_and_dates_are_parsed():
    lines, _ = parse_messy_remittance(
        "data/remittance_messy.txt"
    )

    robert = next(
        line
        for line in lines
        if "Robert" in line.patient_name
    )

    assert robert.date_of_service.isoformat() == "2026-06-15"
    assert robert.procedure_code == "D2740"