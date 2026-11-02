from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field

RiskDecision = Literal["APPROVE", "FLAG_REVIEW", "BLOCK_IMMEDIATE"]

class Transaction(BaseModel):
    txn_id: str
    sender_account: str
    sender_name: Optional[str] = "Anonymous Account"
    receiver_account: str
    receiver_name: Optional[str] = "Merchant Destination"
    amount: float = Field(gt=0.0)
    currency: str = "USD"
    timestamp: float = Field(description="Epoch timestamp in seconds")
    channel: Literal["WEB", "MOBILE_APP", "API", "POS"] = "MOBILE_APP"
    category: Optional[str] = "General Merchant"
    purpose: Optional[str] = "Commercial Payment"
    sender_country: str = "US"
    ip_address: str = "192.168.1.1"
    device_fingerprint: Optional[str] = "fp_default_992"
    ledger_hash: Optional[str] = None
    audit_link: Optional[str] = None

class AnomalyDetail(BaseModel):
    detector: str
    risk_score: float = Field(ge=0.0, le=100.0)
    flagged: bool
    description: str
    extra: Optional[Dict[str, Any]] = None

class FraudEvaluationResult(BaseModel):
    txn_id: str
    sender_account: str
    sender_name: Optional[str] = "Anonymous Account"
    receiver_account: str
    receiver_name: Optional[str] = "Merchant Destination"
    amount: float
    currency: str = "USD"
    category: Optional[str] = "General Merchant"
    purpose: Optional[str] = "Commercial Payment"
    composite_fraud_score: float = Field(ge=0.0, le=100.0)
    risk_decision: RiskDecision
    latency_ms: float
    breakdown: List[AnomalyDetail]
    is_circular_ring_participant: bool = False
    detected_cycle: Optional[List[str]] = None
    smurfing_cluster_detected: bool = False
    synthetic_bustout_detected: bool = False
    adverse_action_code: Optional[str] = "STANDARD-TRANSACTION-CLEAR"
    regulatory_reporting_advice: Optional[str] = "No regulatory reporting required."
    factor_attribution: Optional[Dict[str, float]] = None
    evaluated_at: str
    ledger_hash: Optional[str] = None
    audit_link: Optional[str] = None

class FraudCase(BaseModel):
    case_id: str
    txn_id: str
    severity: Literal["CRITICAL_INTERCEPT", "AML_STRUCTURING", "VELOCITY_BURST", "SYNTHETIC_BUSTOUT", "REVIEW_REQUIRED"]
    sender_account: str
    sender_name: str
    amount: float
    decision: RiskDecision
    composite_score: float
    adverse_action_code: str
    status: Literal["OPEN_INVESTIGATION", "CONFIRMED_FRAUD_FROZEN", "FALSE_POSITIVE_CLEARED"]
    sar_filing_status: Literal["SAR_MANDATORY", "SAR_FILED", "NOT_REQUIRED"]
    created_at: str
    investigator_notes: Optional[str] = None

class SARFilingDocument(BaseModel):
    filing_id: str
    form_type: str = "FinCEN Form 111 (Suspicious Activity Report)"
    case_id: str
    filing_date: str
    filing_institution: str = "FraudSentinel Enterprise BSA/AML Financial Operations"
    primary_suspect: Dict[str, Any]
    suspicious_activity_classification: List[str]
    total_suspicious_amount_usd: float
    chronological_narrative: str
    bsa_compliance_officer_signature: str = "Kushagra Gupta (Chief BSA/AML Compliance Officer)"

class BatchStreamRequest(BaseModel):
    transactions: List[Transaction]

class SentinelMetrics(BaseModel):
    total_processed: int
    approved: int
    flagged: int
    blocked: int
    fraud_rings_detected: int
    aml_cases_opened: int = 0
    avg_latency_ms: float
