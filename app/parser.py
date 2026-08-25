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