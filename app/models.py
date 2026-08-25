from datetime import date
from typing import Optional

from pydantic import BaseModel


class ExpectedClaim(BaseModel):
    claim_id: str
    patient_name: str
    date_of_birth: date
    provider_id: str
    date_of_service: date
    procedure_code: str
    procedure_desc: str
    billed_amount: float
    expected_insurance: float
    has_secondary: bool


class RemittanceLine(BaseModel):
    patient_name: str
    date_of_service: date
    provider: str
    procedure_code: str
    billed_amount: float
    allowed_amount: float
    insurance_paid: float
    adjustment: float
    patient_responsibility: float
    notes: Optional[str] = None


class ReconciledLine(BaseModel):
    claim_id: Optional[str]
    patient_name: str
    procedure_code: str
    billed_amount: float
    allowed_amount: float
    insurance_paid: float
    adjustment: float
    patient_balance: float
    expected_insurance: Optional[float]
    expected_provider: Optional[str]
    payment_provider: str
    flags: list[str]
    status: str


class ReconciliationResult(BaseModel):
    bulk_total: float
    allocated_sum: float
    variance: float
    batch_status: str
    lines: list[ReconciledLine]