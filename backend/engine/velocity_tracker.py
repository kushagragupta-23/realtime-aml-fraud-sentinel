import time
from collections import defaultdict, deque
from typing import Dict, Deque, Tuple
from backend.models.schemas import Transaction, AnomalyDetail

class VelocityTracker:
    """
    Tracks sliding-window transaction velocities per account and IP address.
    Flags burst velocities typical of botnets, carding attacks, and automated credential stuffing.
    """

    def __init__(self, window_short_sec: float = 60.0, window_long_sec: float = 600.0):
        self.window_short = window_short_sec
        self.window_long = window_long_sec
        # sender_account -> deque of (timestamp, amount)
        self.account_history: Dict[str, Deque[Tuple[float, float]]] = defaultdict(deque)
        # ip -> deque of timestamps
        self.ip_history: Dict[str, Deque[float]] = defaultdict(deque)

    def evaluate(self, txn: Transaction) -> AnomalyDetail:
        now = txn.timestamp or time.time()
        acc = txn.sender_account
        ip = txn.ip_address

        # Prune old records
        q_acc = self.account_history[acc]
        while q_acc and now - q_acc[0][0] > self.window_long:
            q_acc.popleft()

        q_ip = self.ip_history[ip]
        while q_ip and now - q_ip[0] > self.window_long:
            q_ip.popleft()

        # Count short-term bursts (last 60s)
        recent_txns_60s = sum(1 for t, _ in q_acc if now - t <= self.window_short)
        recent_ip_60s = sum(1 for t in q_ip if now - t <= self.window_short)

        score = 0.0
        reasons = []

        if recent_txns_60s >= 4:
            score += 80.0
            reasons.append(f"High account velocity burst: {recent_txns_60s + 1} transactions within {int(self.window_short)}s.")
        elif recent_txns_60s >= 2:
            score += 35.0
            reasons.append(f"Moderate velocity increase: {recent_txns_60s + 1} transactions within {int(self.window_short)}s.")

        if recent_ip_60s >= 6:
            score = max(score, 85.0)
            reasons.append(f"IP concurrency spike: {recent_ip_60s + 1} transactions originating from {ip}.")

        score = min(100.0, score)
        flagged = score >= 45.0
        desc = " | ".join(reasons) if reasons else f"Account velocity normal ({recent_txns_60s} prior events in 60s window)."

        # Record current transaction
        q_acc.append((now, txn.amount))
        q_ip.append(now)

        return AnomalyDetail(
            detector="Velocity Engine",
            risk_score=round(score, 1),
            flagged=flagged,
            description=desc
        )

