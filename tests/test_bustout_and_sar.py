import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.models.schemas import Transaction
from backend.engine.bust_out_detector import BustOutDetector
from backend.engine.sentinel_orchestrator import FraudSentinelOrchestrator

client = TestClient(app)

def test_bust_out_rapid_credit_exhaustion():
    detector = BustOutDetector(credit_limit_default=10000.0)
    # Txn 1: 5,000 for regular active account
    t1 = Transaction(
        txn_id="BO_1",
        sender_account="ACC_ACTIVE_USER_42",
        receiver_account="ACC_EXTERNAL_WALLET",
        amount=5000.0,
        timestamp=1730000000.0
    )
    detail1, _ = detector.evaluate(t1)
    assert not detail1.flagged

    # Txn 2: 4,500 (Total 9,500 / 10,000 = 95% utilization in < 1h)
    t2 = Transaction(
        txn_id="BO_2",
        sender_account="ACC_ACTIVE_USER_42",
        receiver_account="ACC_EXTERNAL_WALLET",
        amount=4500.0,
        timestamp=1730000100.0
    )
    detail2, extra2 = detector.evaluate(t2)
    assert detail2.flagged
    assert detail2.risk_score >= 90.0
    assert extra2["bust_out_type"] == "RAPID_CREDIT_LINE_BUSTOUT"
    assert extra2["adverse_code"] == "AA-BUSTOUT-EXHAUSTION"

def test_dormant_account_awakening_bust_out():
    detector = BustOutDetector()
    # Account tagged with synthetic or bustout simulates dormant creation date
    t = Transaction(
        txn_id="DORMANT_1",
        sender_account="ACC_SYNTHETIC_DORMANT_99",
        receiver_account="ACC_CRYPTO_ONRAMP",
        amount=5000.0,
        timestamp=1730000000.0
    )
    detail, extra = detector.evaluate(t)
    assert detail.flagged
    assert extra["bust_out_type"] == "DORMANT_TO_HYPERACTIVE_SURGE"
    assert extra["adverse_code"] == "AA-DORMANCY-AWAKENING"

def test_topology_graph_endpoint():
    res = client.get("/api/v1/topology/graph?limit=30")
    assert res.status_code == 200
    data = res.json()
    assert "nodes" in data
    assert "links" in data
    assert "total_nodes" in data

def test_sar_narrative_export_workflow():
    # 1. Trigger an intercept to generate a case
    t = Transaction(
        txn_id="SAR_TXN_999",
        sender_account="ACC_SMURF_MASTER",
        receiver_account="ACC_SMURF_MASTER",  # self-transfer: always escalated, so the test does not depend on other tests
        amount=9500.0,
        timestamp=1730000000.0
    )
    # Stream transactions to trigger AML structuring
    client.post("/api/v1/evaluate", json=t.model_dump())
    
    # 2. Check cases
    cases_res = client.get("/api/v1/cases")
    assert cases_res.status_code == 200
    cases = cases_res.json()
    assert len(cases) >= 1
    target_case = cases[-1]
    case_id = target_case["case_id"]

    # 3. Export SAR Narrative
    sar_res = client.get(f"/api/v1/cases/{case_id}/export-sar")
    assert sar_res.status_code == 200
    sar_data = sar_res.json()
    assert sar_data["form_type"] == "FinCEN Form 111 (Suspicious Activity Report)"
    assert sar_data["case_id"] == case_id
    assert "PART I - SUBJECT INFORMATION" in sar_data["chronological_narrative"]
    assert sar_data["bsa_compliance_officer_signature"]  # placeholder for the filing officer, never a real person's credential
