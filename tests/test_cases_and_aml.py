import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.models.schemas import Transaction

client = TestClient(app)

def test_fan_in_mule_aggregation():
    # 4 distinct senders sending to 1 collector
    collector = "ACC_COLLECTOR_99"
    for i in range(4):
        txn = {
            "txn_id": f"MULE_{i+1}",
            "sender_account": f"ACC_MULE_{i+1}",
            "receiver_account": collector,
            "amount": 4500.0,
            "timestamp": 1730000000.0 + i*10,
            "channel": "API"
        }
        res = client.post("/api/v1/evaluate", json=txn)
        assert res.status_code == 200
        data = res.json()
        if i >= 3:
            assert data["adverse_action_code"] in ["AML-STRUCTURING-FANIN", "GRAPH-CAROUSEL-CYCLE"]
            assert data["composite_fraud_score"] >= 65.0

def test_device_sybil_collision():
    shared_fp = "hardware_canvas_botnet_007"
    for i in range(3):
        txn = {
            "txn_id": f"BOT_{i+1}",
            "sender_account": f"ACC_BOT_{i+1}",
            "receiver_account": "ACC_MERCHANT_XYZ",
            "amount": 250.0,
            "timestamp": 1730000100.0 + i*5,
            "channel": "WEB",
            "device_fingerprint": shared_fp
        }
        res = client.post("/api/v1/evaluate", json=txn)
        assert res.status_code == 200
        data = res.json()
        if i >= 2:
            assert data["adverse_action_code"] == "DEVICE-SYBIL-COLLISION"

def test_case_management_and_sar_resolution():
    # Trigger a high risk transaction to create a case
    txn = {
        "txn_id": "CRIT_TXN_999",
        "sender_account": "ACC_JEOPARDY",
        "receiver_account": "ACC_SHELL_OFFSHORE",
        "amount": 950000.0,
        "timestamp": 1730000200.0,
        "channel": "API"
    }
    eval_res = client.post("/api/v1/evaluate", json=txn)
    assert eval_res.status_code == 200
    assert eval_res.json()["risk_decision"] == "BLOCK_IMMEDIATE"

    # Query cases
    cases_res = client.get("/api/v1/cases")
    assert cases_res.status_code == 200
    cases = cases_res.json()
    assert len(cases) > 0

    target_case = next((c for c in cases if c["txn_id"] == "CRIT_TXN_999"), cases[0])
    case_id = target_case["case_id"]

    # Resolve case with Freeze & SAR Filing
    res_action = client.post(f"/api/v1/cases/{case_id}/resolve", json={"action": "CONFIRM_FRAUD_FREEZE"})
    assert res_action.status_code == 200
    updated = res_action.json()["updated_case"]
    assert updated["status"] == "CONFIRMED_FRAUD_FROZEN"
    assert updated["sar_filing_status"] == "SAR_FILED"
