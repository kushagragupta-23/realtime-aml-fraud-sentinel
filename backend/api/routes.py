import os
import json
import csv
import io
from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException, UploadFile, File, Body
from backend.models.schemas import (
    Transaction,
    FraudEvaluationResult,
    BatchStreamRequest,
    SentinelMetrics,
    FraudCase,
    SARFilingDocument
)
from backend.engine.sentinel_orchestrator import FraudSentinelOrchestrator
from backend.engine.elliptic_model import benchmark as elliptic_benchmark, get_model as get_elliptic_model

router = APIRouter(prefix="/api/v1", tags=["Fraud Sentinel"])

sentinel = FraudSentinelOrchestrator()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")

@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Real-Time Fraud & Anomaly Sentinel",
        "version": "2.0.0",
        "active_detectors": [
            "NetworkX Carousel Directed Cycle",
            "AML Fan-In & Fan-Out Smurfing",
            "Welford Online Z-Score ML",
            "Sliding-Window Velocity Deque",
            "Device Sybil Fingerprint Collision"
        ],
        "sample_datasets_available": len([f for f in os.listdir(DATA_DIR) if f.endswith(".json")]) if os.path.exists(DATA_DIR) else 0,
        "active_cases_count": len(sentinel.cases_store)
    }

@router.get("/metrics", response_model=SentinelMetrics)
def get_metrics():
    return sentinel.get_metrics()

@router.get("/cases", response_model=List[FraudCase])
def list_fraud_cases():
    """Returns active investigations in the Fraud Ops Case Management Workbench."""
    return list(sentinel.cases_store.values())

@router.post("/cases/{case_id}/resolve")
def resolve_fraud_case(case_id: str, payload: Dict[str, Any] = Body(...)):
    """Resolves an investigator case (CONFIRM_FRAUD_FREEZE, FALSE_POSITIVE_CLEARED)."""
    if case_id not in sentinel.cases_store:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    
    action = payload.get("action", "CONFIRM_FRAUD_FREEZE")
    case = sentinel.cases_store[case_id]
    
    if action == "CONFIRM_FRAUD_FREEZE":
        case.status = "CONFIRMED_FRAUD_FROZEN"
        case.sar_filing_status = "SAR_FILED"
        case.investigator_notes = f"Confirmed fraud by investigator. Originator account {case.sender_account} frozen. FinCEN SAR filed."
    elif action == "FALSE_POSITIVE_CLEARED":
        case.status = "FALSE_POSITIVE_CLEARED"
        case.sar_filing_status = "NOT_REQUIRED"
        case.investigator_notes = f"Verified legitimate user transaction. Whitelisted sender {case.sender_account}."
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action '{action}'. Use CONFIRM_FRAUD_FREEZE or FALSE_POSITIVE_CLEARED.")

    return {
        "status": "success",
        "case_id": case_id,
        "action_taken": action,
        "updated_case": case
    }

@router.get("/samples")
def list_samples() -> List[Dict[str, str]]:
    samples = []
    if os.path.exists(DATA_DIR):
        for filename in sorted(os.listdir(DATA_DIR)):
            if filename.endswith(".json"):
                title = filename.replace(".json", "").replace("_", " ").title()
                samples.append({
                    "id": filename,
                    "title": title
                })
    return samples

@router.get("/samples/{sample_id}")
def get_sample_content(sample_id: str):
    file_path = os.path.join(DATA_DIR, sample_id)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Sample '{sample_id}' not found.")
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)

@router.post("/evaluate", response_model=FraudEvaluationResult)
def evaluate_transaction(txn: Transaction):
    return sentinel.evaluate_transaction(txn)

@router.post("/stream-batch", response_model=List[FraudEvaluationResult])
def process_batch(request: BatchStreamRequest):
    results = []
    for txn in request.transactions:
        res = sentinel.evaluate_transaction(txn)
        results.append(res)
    return results

@router.post("/upload-stream", response_model=List[FraudEvaluationResult])
async def upload_stream_file(file: UploadFile = File(...)):
    """
    Accepts JSON or CSV transaction files uploaded by the user,
    evaluates them in real-time, and returns streaming fraud decisions.
    """
    contents = await file.read()
    filename = file.filename.lower()
    transactions: List[Transaction] = []

    if filename.endswith(".json"):
        try:
            raw_data = json.loads(contents.decode("utf-8"))
            if isinstance(raw_data, dict):
                raw_data = raw_data.get("transactions", [raw_data])
            for item in raw_data:
                transactions.append(Transaction(**item))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON format: {str(e)}")

    elif filename.endswith(".csv"):
        try:
            reader = csv.DictReader(io.StringIO(contents.decode("utf-8")))
            import time
            for idx, row in enumerate(reader):
                transactions.append(Transaction(
                    txn_id=row.get("txn_id", f"CSV_TXN_{idx+1:04d}"),
                    sender_account=row.get("sender_account", "ACC_UNKNOWN"),
                    sender_name=row.get("sender_name", row.get("sender_account", "User")),
                    receiver_account=row.get("receiver_account", "ACC_MERCHANT"),
                    receiver_name=row.get("receiver_name", "Merchant"),
                    amount=float(row.get("amount", 10.0)),
                    currency=row.get("currency", "USD"),
                    timestamp=float(row.get("timestamp", time.time())),
                    channel=row.get("channel", "MOBILE_APP"),
                    category=row.get("category", "Commercial Payment"),
                    purpose=row.get("purpose", "Payment Remittance"),
                    sender_country=row.get("sender_country", "US"),
                    ip_address=row.get("ip_address", "192.168.1.1"),
                    device_fingerprint=row.get("device_fingerprint", "fp_default_992")
                ))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid CSV format: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail="Only .json and .csv files are supported for transaction streaming.")

    if not transactions:
        raise HTTPException(status_code=400, detail="No valid transactions parsed from uploaded file.")

    results = []
    for txn in transactions:
        res = sentinel.evaluate_transaction(txn)
        results.append(res)
    return results

@router.get("/topology/graph")
def get_topology_graph(limit: int = 50):
    """Returns the live directed graph topology with node roles (money mule collector, smurfer) for visualization."""
    return sentinel.graph.get_topology_graph(max_nodes=limit)

@router.get("/cases/{case_id}/export-sar", response_model=SARFilingDocument)
def export_sar_narrative(case_id: str):
    """Generates an official FinCEN Form 111 (SAR) BSA/AML legal narrative document."""
    if case_id not in sentinel.cases_store:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    case = sentinel.cases_store[case_id]
    
    # Generate structured narrative
    narrative = (
        f"PART I - SUBJECT INFORMATION:\n"
        f"Primary Originator Account: {case.sender_account} ({case.sender_name}).\n"
        f"Suspicious Action Code: {case.adverse_action_code}.\n"
        f"Interception Severity: {case.severity} with composite risk score of {case.composite_score}/100.\n\n"
        f"PART II - SUSPICIOUS ACTIVITY SUMMARY:\n"
        f"On {case.created_at}, automated transaction monitoring system FraudSentinel v2.0 intercepted a high-risk payment "
        f"totaling ${case.amount:,.2f} USD under Transaction Reference {case.txn_id}. The transaction exhibited patterns consistent "
        f"with {case.adverse_action_code.replace('-', ' ')}. Decision taken: {case.decision}.\n\n"
        f"PART III - CHRONOLOGICAL INVESTIGATION NARRATIVE:\n"
        f"During real-time directed network topology and velocity inspection, the Sentinel identified anomalous routing:\n"
        f"- Investigator Advice: {case.investigator_notes}\n"
        f"- Regulatory Finding: Transaction matches criteria under FinCEN 31 CFR § 1020.320 for mandatory suspicious activity reporting.\n"
        f"The subject account was subsequently placed under operational freeze. Further forensic tracing of downstream mule "
        f"accounts is ongoing under BSA/AML protocol."
    )

    classifications = ["Money Laundering / Structuring"]
    if "RING" in case.adverse_action_code or "CAROUSEL" in case.adverse_action_code:
        classifications.append("Circular Carousel Invoicing Fraud")
    if "FANIN" in case.adverse_action_code or "FANOUT" in case.adverse_action_code:
        classifications.append("Smurfing / Funnel Account Network")
    if "BUSTOUT" in case.adverse_action_code:
        classifications.append("Synthetic Identity Bust-Out Fraud")
    if "SYBIL" in case.adverse_action_code:
        classifications.append("Automated Sybil Botnet Infrastructure")

    from datetime import datetime, timezone
    return SARFilingDocument(
        filing_id=f"SAR-{case.case_id}-{datetime.now(timezone.utc).strftime('%Y%m%d')}",
        case_id=case.case_id,
        filing_date=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        primary_suspect={
            "account_id": case.sender_account,
            "legal_name": case.sender_name,
            "status": case.status
        },
        suspicious_activity_classification=classifications,
        total_suspicious_amount_usd=case.amount,
        chronological_narrative=narrative,
        bsa_compliance_officer_signature="[Compliance officer name and title]"
    )

@router.post("/reset")
def reset_sentinel_state():
    global sentinel
    sentinel = FraudSentinelOrchestrator()
    return {"status": "success", "message": "Sentinel graph, cases, and sliding windows reset."}


@router.get("/ml/benchmark")
def ml_benchmark():
    """Results of the Elliptic Bitcoin benchmark (trained on time steps 1-34, tested on 35-49)."""
    result = elliptic_benchmark()
    if result is None:
        raise HTTPException(status_code=404, detail="Run `python -m ml.train_elliptic` to produce the benchmark.")
    return result


@router.post("/ml/score")
def ml_score(payload: Dict[str, Any] = Body(..., examples=[{"features": [[1] + [0.0] * 165]}])):
    """Score Elliptic-format transactions (166 values each: time step, 93 local, 72 aggregated features)."""
    model = get_elliptic_model()
    if model is None:
        raise HTTPException(status_code=503, detail="Elliptic model file not found in models/.")
    try:
        return {"model": "gradient boosting trained on Elliptic", "results": model.score(payload.get("features", []))}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
