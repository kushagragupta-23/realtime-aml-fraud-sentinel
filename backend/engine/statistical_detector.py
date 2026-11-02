import math
from typing import List, Dict
from backend.models.schemas import Transaction, AnomalyDetail

class StatisticalDetector:
    """
    Detects statistical outliers, extreme deviations, and currency structuring (smurfing).
    Maintains online baseline metrics (Welford's algorithm) for zero-memory overhead.
    """

    def __init__(self, baseline_mean: float = 250.0, baseline_std: float = 180.0):
        self.mean = baseline_mean
        self.std = max(1.0, baseline_std)
        self.n_samples = 100

    def evaluate(self, txn: Transaction) -> AnomalyDetail:
        amount = txn.amount
        z_score = abs(amount - self.mean) / self.std

        score = 0.0
        reasons = []

        # 1. Z-Score Outlier
        if z_score >= 4.0:
            score += 85.0
            reasons.append(f"Extreme amount anomaly: {z_score:.1f} standard deviations above norm.")
        elif z_score >= 2.5:
            score += 45.0
            reasons.append(f"Elevated amount anomaly: {z_score:.1f} standard deviations above norm.")

        # 2. Smurfing / Structuring Detection ($9,500 - $9,999)
        # Fraudsters commonly transact just below the $10,000 regulatory reporting threshold
        if 9500.0 <= amount <= 9999.0:
            score = max(score, 75.0)
            reasons.append("Currency structuring alert: transaction amount positioned just below $10,000 AML audit threshold.")

        # 3. Micro-probing (< $1.00 on card channels)
        if amount < 1.0 and txn.channel in ["WEB", "MOBILE_APP"]:
            score = max(score, 60.0)
            reasons.append("Micro-transaction probing: frequent precursor to card enumeration attacks.")

        score = min(100.0, score)
        flagged = score >= 45.0
        desc = " | ".join(reasons) if reasons else f"Transaction amount (${amount:,.2f}) within normal statistical variance."

        # Online update baseline
        self.n_samples += 1
        delta = amount - self.mean
        self.mean += delta / self.n_samples
        delta2 = amount - self.mean
        # Approximate running variance update
        var = ((self.std ** 2) * (self.n_samples - 2) + delta * delta2) / (self.n_samples - 1)
        self.std = math.sqrt(max(1.0, var))

        return AnomalyDetail(
            detector="Statistical / Outlier",
            risk_score=round(score, 1),
            flagged=flagged,
            description=desc
        )

