import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_health():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

def test_metrics():
    res = client.get("/api/v1/metrics")
    assert res.status_code == 200
    m = res.json()
    assert "total_processed" in m

def test_evaluate_single():
    payload = {
        "txn_id": "TEST_TXN_01",
        "sender_account": "ACC_TEST_SENDER",
        "receiver_account": "ACC_TEST_REC",
        "amount": 25.50,
        "currency": "USD",
        "timestamp": 1730000000.0,
        "channel": "MOBILE_APP",
        "sender_country": "US",
        "ip_address": "127.0.0.1"
    }
    res = client.post("/api/v1/evaluate", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["txn_id"] == "TEST_TXN_01"
    assert data["risk_decision"] == "APPROVE"
    assert len(data["breakdown"]) == 4
    assert data["latency_ms"] >= 0.0

def test_batch_stream():
    payload = {
        "transactions": [
            {
                "txn_id": "B1",
                "sender_account": "ACC_1",
                "receiver_account": "ACC_2",
                "amount": 10.0,
                "timestamp": 1730000000.0
            },
            {
                "txn_id": "B2",
                "sender_account": "ACC_2",
                "receiver_account": "ACC_1",
                "amount": 10.0,
                "timestamp": 1730000001.0
            }
        ]
    }
    res = client.post("/api/v1/stream-batch", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 2
    # B2 should complete the ring between ACC_1 and ACC_2
    assert data[1]["is_circular_ring_participant"] is True



def test_upload_stream_json():
    import json
    data = [
        {
            "txn_id": "UPLOAD_TXN_01",
            "sender_account": "ACC_UP_01",
            "receiver_account": "ACC_UP_02",
            "amount": 55.0,
            "timestamp": 1730000000.0,
            "category": "Retail",
            "purpose": "Sample upload purchase"
        }
    ]
    file_bytes = json.dumps(data).encode("utf-8")
    res = client.post("/api/v1/upload-stream", files={"file": ("stream.json", file_bytes, "application/json")})
    assert res.status_code == 200
    results = res.json()
    assert len(results) == 1
    assert results[0]["txn_id"] == "UPLOAD_TXN_01"

def test_upload_stream_csv():
    csv_content = "txn_id,sender_account,receiver_account,amount,timestamp,category,purpose\nCSV_01,ACC_S1,ACC_R1,75.5,1730000000,Dining,Lunch wire\n"
    res = client.post("/api/v1/upload-stream", files={"file": ("stream.csv", csv_content.encode("utf-8"), "text/csv")})
    assert res.status_code == 200
    results = res.json()
    assert len(results) == 1
    assert results[0]["txn_id"] == "CSV_01"
