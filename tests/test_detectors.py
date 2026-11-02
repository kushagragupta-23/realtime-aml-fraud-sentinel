import pytest
from backend.models.schemas import Transaction
from backend.engine.statistical_detector import StatisticalDetector
from backend.engine.velocity_tracker import VelocityTracker

def test_statistical_outlier_detection():
    detector = StatisticalDetector(baseline_mean=200.0, baseline_std=50.0)
    
    # Normal transaction
    txn_norm = Transaction(
        txn_id="TX_1", sender_account="ACC_1", receiver_account="ACC_2",
        amount=195.0, timestamp=1730000000.0
    )
    res_norm = detector.evaluate(txn_norm)
    assert res_norm.flagged is False
    assert res_norm.risk_score < 40.0

    # Extreme outlier ($15,000)
    txn_outlier = Transaction(
        txn_id="TX_2", sender_account="ACC_1", receiver_account="ACC_2",
        amount=15000.0, timestamp=1730000001.0
    )
    res_outlier = detector.evaluate(txn_outlier)
    assert res_outlier.flagged is True
    assert res_outlier.risk_score >= 80.0

def test_velocity_burst_detection():
    tracker = VelocityTracker(window_short_sec=60.0)

    # Fire 5 quick transactions in 10 seconds
    for i in range(5):
        txn = Transaction(
            txn_id=f"TX_BURST_{i}", sender_account="ACC_BOT_99", receiver_account=f"ACC_REC_{i}",
            amount=20.0, timestamp=1730000000.0 + (i * 2)
        )
        res = tracker.evaluate(txn)

    # The 5th transaction should trigger high velocity flag
    assert res.flagged is True
    assert res.risk_score >= 70.0

