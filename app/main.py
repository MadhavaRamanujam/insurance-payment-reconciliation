from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from .parser import (
    extract_bulk_total,
    parse_clean_csv,
    parse_messy_remittance,
)
from .reconciliation import load_claims, reconcile


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"


app = FastAPI(
    title="Insurance Payment Reconciliation",
    version="1.0.0",
)


def run_reconciliation(source: str):
    claims, providers = load_claims(
        str(DATA_DIR / "expected_claims.json")
    )

    if source == "clean":
        payments = parse_clean_csv(
            str(DATA_DIR / "remittance_clean.csv")
        )

        bulk_total = extract_bulk_total(
            str(DATA_DIR / "remittance_clean.csv")
        )

    elif source == "messy":
        payments, bulk_total = parse_messy_remittance(
            str(DATA_DIR / "remittance_messy.txt")
        )

    else:
        raise ValueError(
            "source must be 'clean' or 'messy'"
        )

    return reconcile(
        payments,
        claims,
        providers,
        bulk_total,
    )


@app.get("/")
def home():
    return FileResponse(
        STATIC_DIR / "index.html"
    )


@app.get("/api/reconcile/{source}")
def reconcile_batch(source: str):
    try:
        result = run_reconciliation(source)
        return result.model_dump()

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )