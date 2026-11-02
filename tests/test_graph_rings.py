import pytest
from backend.models.schemas import Transaction
from backend.engine.graph_ring_detector import GraphRingDetector

def test_circular_ring_detection():
    detector = GraphRingDetector()

    # Step 1: A -> B
    t1 = Transaction(
        txn_id="R1", sender_account="ACC_A", receiver_account="ACC_B",
        amount=10000.0, timestamp=1730000000.0
    )
    detail, is_ring, _ = detector.evaluate(t1)
    assert is_ring is False

    # Step 2: B -> C
    t2 = Transaction(
        txn_id="R2", sender_account="ACC_B", receiver_account="ACC_C",
        amount=9900.0, timestamp=1730000005.0
    )
    detail, is_ring, _ = detector.evaluate(t2)
    assert is_ring is False

    # Step 3: C -> A (Closes the cycle!)
    t3 = Transaction(
        txn_id="R3", sender_account="ACC_C", receiver_account="ACC_A",
        amount=9800.0, timestamp=1730000010.0
    )
    detail, is_ring, cycle = detector.evaluate(t3)
    assert is_ring is True
    assert detail.flagged is True
    assert detail.risk_score >= 85.0
    assert cycle is not None
    assert len(cycle) >= 3

def test_self_loop_detection():
    detector = GraphRingDetector()
    t_self = Transaction(
        txn_id="SELF_1", sender_account="ACC_SAME", receiver_account="ACC_SAME",
        amount=500.0, timestamp=1730000000.0
    )
    detail, is_ring, _ = detector.evaluate(t_self)
    assert is_ring is True
    assert detail.risk_score >= 90.0

