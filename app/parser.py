import re
from datetime import date
from typing import Any

import pandas as pd
from dateutil import parser as date_parser

from .models import RemittanceLine


def normalize_name(name: str) -> str:
    """Normalize names so different formats can be compared."""
    name = name.strip()

    if "," in name:
        last, first = [part.strip() for part in name.split(",", 1)]
        name = f"{first} {last}"

    name = name.lower()
    name = re.sub(r"[^a-z0-9\s]", "", name)
    name = re.sub(r"\s+", " ", name)

    return name.strip()


def normalize_provider(provider: str) -> str:
    """Normalize provider names such as Dr. Adams and Dr Adams."""
    provider = provider.strip().lower()
    provider = provider.replace(".", "")
    provider = re.sub(r"\s+", " ", provider)

    if provider.startswith("dr "):
        provider = provider[3:]

    return provider.strip()


def parse_date(value: str) -> date:
    """Parse common date formats into a date object."""
    return date_parser.parse(value, dayfirst=False).date()


def parse_money(value: Any) -> float:
    """Convert currency-like values into floats."""
    if value is None or pd.isna(value):
        return 0.0

    value = str(value).strip()
    value = value.replace("$", "")
    value = value.replace(",", "")

    return float(value)


def parse_clean_csv(path: str) -> list[RemittanceLine]:
    """Parse the supplied clean remittance CSV."""
    df = pd.read_csv(path)

    lines = []

    for _, row in df.iterrows():
        lines.append(
            RemittanceLine(
                patient_name=str(row["patient_name"]),
                date_of_service=parse_date(str(row["date_of_service"])),
                provider=str(row["provider_paid"]),
                procedure_code=str(row["procedure_code"]),
                billed_amount=parse_money(row["billed_amount"]),
                allowed_amount=parse_money(row["allowed_amount"]),
                insurance_paid=parse_money(row["insurance_paid"]),
                adjustment=parse_money(row["adjustment"]),
                patient_responsibility=parse_money(
                    row["patient_responsibility"]
                ),
                notes=(
                    str(row["notes"])
                    if pd.notna(row["notes"])
                    else None
                ),
            )
        )

    return lines


def extract_bulk_total(path: str) -> float:
    """Read the bulk payment total from the clean CSV."""
    df = pd.read_csv(path)

    totals = df["bulk_total"].dropna().unique()

    if len(totals) != 1:
        raise ValueError("Expected exactly one bulk_total for the batch.")

    return float(totals[0])

def parse_messy_remittance(path: str) -> tuple[list[RemittanceLine], float]:
    """
    Parse the supplied free-text remittance advice.

    The parser extracts the batch bulk total and one structured
    RemittanceLine from each patient section.
    """

    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    # ---------------------------------------------------------
    # Batch total
    # ---------------------------------------------------------

    bulk_match = re.search(
        r"Bulk Payment Total:\s*\$?([\d,]+(?:\.\d{2})?)",
        text,
        flags=re.IGNORECASE,
    )

    if not bulk_match:
        raise ValueError("Could not find bulk payment total.")

    bulk_total = parse_money(bulk_match.group(1))

    # ---------------------------------------------------------
    # Split into patient sections
    # ---------------------------------------------------------

    sections = re.split(
        r"\n\s*Patient\s*:?",
        text,
        flags=re.IGNORECASE,
    )

    lines = []

    for section in sections[1:]:

        # -----------------------------------------------------
        # Patient
        # -----------------------------------------------------

        patient_match = re.match(
            r"\s*([^\n]+?)\s+DOS\b",
            section,
            flags=re.IGNORECASE,
        )

        if not patient_match:
            continue

        patient_name = patient_match.group(1).strip()

        # -----------------------------------------------------
        # Date of service
        # -----------------------------------------------------

        dos_match = re.search(
            r"DOS\s*:?\s*(?:\n\s*)?([0-9]{1,4}[/-][0-9]{1,2}[/-][0-9]{1,4})",
            section,
            flags=re.IGNORECASE,
        )

        if not dos_match:
            raise ValueError(
                f"Could not find DOS for {patient_name}"
            )

        date_of_service = parse_date(dos_match.group(1))

        # -----------------------------------------------------
        # Provider
        # -----------------------------------------------------

        provider_match = re.search(
            r"Provider\s*:\s*([^\n]+)",
            section,
            flags=re.IGNORECASE,
        )

        if not provider_match:
            raise ValueError(
                f"Could not find provider for {patient_name}"
            )

        provider = provider_match.group(1).strip()

        # -----------------------------------------------------
        # Procedure code
        # -----------------------------------------------------

        procedure_match = re.search(
            r"(?:Proc\s*:?\s*|^\s*)(D\d{4})\b",
            section,
            flags=re.IGNORECASE | re.MULTILINE,
        )

        if not procedure_match:
            raise ValueError(
                f"Could not find procedure for {patient_name}"
            )

        procedure_code = procedure_match.group(1).upper()

        # -----------------------------------------------------
        # Amount fields
        # -----------------------------------------------------

        billed_match = re.search(
            r"Billed\s*:?\s*\$?\s*([\d,]+(?:\.\d+)?)",
            section,
            flags=re.IGNORECASE,
        )

        allowed_match = re.search(
            r"Allowed\s*:?\s*\$?\s*([\d,]+(?:\.\d+)?)",
            section,
            flags=re.IGNORECASE,
        )

        paid_match = re.search(
            r"Paid\s*:?\s*\$?\s*([\d,]+(?:\.\d+)?)",
            section,
            flags=re.IGNORECASE,
        )

        adjustment_match = re.search(
            r"(?:Adj|Adjustment)\s*:?\s*\$?\s*([\d,]+(?:\.\d+)?)",
            section,
            flags=re.IGNORECASE,
        )

        patient_match_amount = re.search(
            r"(?:PatResp|Patient|PatientResp|Pt Resp)\s*:?\s*\$?\s*([\d,]+(?:\.\d+)?)",
            section,
            flags=re.IGNORECASE,
        )

        if not billed_match:
            raise ValueError(
                f"Could not find billed amount for {patient_name}"
            )

        if not allowed_match:
            raise ValueError(
                f"Could not find allowed amount for {patient_name}"
            )

        if not paid_match:
            raise ValueError(
                f"Could not find paid amount for {patient_name}"
            )

        if not adjustment_match:
            raise ValueError(
                f"Could not find adjustment for {patient_name}"
            )

        if not patient_match_amount:
            raise ValueError(
                f"Could not find patient responsibility for {patient_name}"
            )

        # -----------------------------------------------------
        # Preserve notes
        # -----------------------------------------------------

        notes = None

        note_match = re.search(
            r"\*\*\s*NOTE:\s*(.+)",
            section,
            flags=re.IGNORECASE,
        )

        if note_match:
            notes = note_match.group(1).strip()
        else:
            # The clean CSV has "primary payment only".
            # Keep any non-empty free-text line containing
            # "primary" as a note as well.
            primary_match = re.search(
                r"(primary[^\n]*)",
                section,
                flags=re.IGNORECASE,
            )

            if primary_match:
                notes = primary_match.group(1).strip()

        lines.append(
            RemittanceLine(
                patient_name=patient_name,
                date_of_service=date_of_service,
                provider=provider,
                procedure_code=procedure_code,
                billed_amount=parse_money(billed_match.group(1)),
                allowed_amount=parse_money(allowed_match.group(1)),
                insurance_paid=parse_money(paid_match.group(1)),
                adjustment=parse_money(
                    adjustment_match.group(1)
                ),
                patient_responsibility=parse_money(
                    patient_match_amount.group(1)
                ),
                notes=notes,
            )
        )

    if not lines:
        raise ValueError("No remittance lines were found.")

    return lines, bulk_total