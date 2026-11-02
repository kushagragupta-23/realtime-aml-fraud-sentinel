import time
import hashlib
from datetime import datetime, timezone
from typing import List, Tuple, Dict, Any, Optional
from backend.models.schemas import (
    Transaction,
    AnomalyDetail,
    FraudEvaluationResult,
    RiskDecision,
    SentinelMetrics,
    FraudCase
)
from .statistical_detector import StatisticalDetector
from .velocity_tracker import VelocityTracker
from .graph_ring_detector import GraphRingDetector
from .bust_out_detector import BustOutDetector

class FraudSentinelOrchestrator:
    """
    Real-Time Multi-Dimensional Fraud & AML Sentinel.
    Integrates Graph Topology, High-Frequency Velocity, Welford's ML Outliers,
    Synthetic Identity Bust-Out Velocity, Device Sybil Fingerprinting,
    and Adverse Action Factor Attribution with sub-5ms latency.
    """

    def __init__(self):
        self.statistical = StatisticalDetector()
        self.velocity = VelocityTracker()
        self.graph = GraphRingDetector()
        self.bust_out = BustOutDetector()

        # Telemetry metrics
        self.total_processed = 0
        self.approved_count = 0
        self.flagged_count = 0
        self.blocked_count = 0
        self.fraud_rings_count = 0
        self.total_latency_ms = 0.0

        # Human-in-the-Loop Case Management Workbench Store
        self.cases_store: Dict[str, FraudCase] = {}

    def evaluate_transaction(self, txn: Transaction) -> FraudEvaluationResult:
        start_time = time.perf_counter()

        # 1. Statistical Outlier Detection
        stat_res: AnomalyDetail = self.statistical.evaluate(txn)

        # 2. Velocity Spike Detection
        vel_res: AnomalyDetail = self.velocity.evaluate(txn)

        # 3. Directed Graph Fraud Ring & AML Structuring Detection
        graph_res, is_ring, detected_cycle = self.graph.evaluate(txn)
        extra_info = getattr(graph_res, "extra", {}) or {}

        # 4. Synthetic Identity & Credit Line Bust-Out Detection
        bust_out_res, bust_out_extra = self.bust_out.evaluate(txn)
        is_bust_out = bust_out_res.flagged

        # Composite Score Calculation (Weighted blend across 4 real-time engines)
        # Weights: Statistical 20%, Velocity 20%, Graph Topology 35%, Synthetic Bust-Out 25%
        composite = (
            stat_res.risk_score * 0.20 +
            vel_res.risk_score * 0.20 +
            graph_res.risk_score * 0.35 +
            bust_out_res.risk_score * 0.25
        )

        topo_code = extra_info.get("adverse_code", "STANDARD-TOPOLOGY-CLEAR")
        is_smurfing = "AML-STRUCTURING" in topo_code

        # Escalation rules for verified attack topologies
        if is_ring:
            composite = max(composite, 95.0)
        elif is_smurfing:
            composite = max(composite, 82.0)
        elif is_bust_out:
            composite = max(composite, 85.0)
        elif topo_code == "DEVICE-SYBIL-COLLISION":
            composite = max(composite, 80.0)

        composite = min(100.0, round(composite, 1))

        # Determine Adverse Action Code & Regulatory Reporting Advice
        if is_ring:
            adverse_code = "GRAPH-CAROUSEL-CYCLE"
            advice = "FinCEN SAR filing mandatory. Immediate freeze of originator & counterparty accounts under Carousel Tax Fraud protocol."
        elif topo_code == "AML-STRUCTURING-FANIN":
            adverse_code = "AML-STRUCTURING-FANIN"
            advice = "Structuring Alert: Fan-in money mule funnel detected. Mandatory FinCEN Form 111 filing required."
        elif topo_code == "AML-STRUCTURING-FANOUT":
            adverse_code = "AML-STRUCTURING-FANOUT"
            advice = "Smurfing Alert: Coordinated structured disbursements below $10,000 reporting threshold. Escalate to AML Compliance."
        elif topo_code == "DEVICE-SYBIL-COLLISION":
            adverse_code = "DEVICE-SYBIL-COLLISION"
            advice = "Sybil Attack: Multiple distinct account identities operating from identical hardware fingerprint. Block automated botnet."
        elif is_bust_out:
            adverse_code = bust_out_extra.get("adverse_code", "AA-BUSTOUT-EXHAUSTION")
            advice = f"Synthetic Identity / Bust-Out Alert: {bust_out_res.description}. Restrict credit facility and initiate physical KYC re-verification."
        elif vel_res.flagged:
            adverse_code = "VELOCITY-BURST-ATTACK"
            advice = "Carding or high-frequency automated script suspected. Step-up multi-factor challenge required."
        elif stat_res.flagged:
            adverse_code = "STATISTICAL-OUTLIER-AMOUNT"
            advice = "Transaction amount significantly exceeds account baseline (Z-score > 3.0). Standard step-up review."
        else:
            adverse_code = "STANDARD-TRANSACTION-CLEAR"
            advice = "No regulatory adverse reporting required."

        # Decision thresholding
        if composite >= 75.0 or is_ring:
            decision: RiskDecision = "BLOCK_IMMEDIATE"
            self.blocked_count += 1
        elif composite >= 40.0:
            decision = "FLAG_REVIEW"
            self.flagged_count += 1
        else:
            decision = "APPROVE"
            self.approved_count += 1

        if is_ring:
            self.fraud_rings_count += 1

        end_time = time.perf_counter()
        latency_ms = round((end_time - start_time) * 1000.0, 2)

        # Update telemetry
        self.total_processed += 1
        self.total_latency_ms += latency_ms

        # Multi-factor attribution percentages
        total_pts = stat_res.risk_score + vel_res.risk_score + graph_res.risk_score + bust_out_res.risk_score
        if total_pts > 0:
            factor_attribution = {
                "statistical_pct": round((stat_res.risk_score / total_pts) * 100, 1),
                "velocity_pct": round((vel_res.risk_score / total_pts) * 100, 1),
                "graph_topology_pct": round((graph_res.risk_score / total_pts) * 100, 1),
                "bust_out_pct": round((bust_out_res.risk_score / total_pts) * 100, 1)
            }
        else:
            factor_attribution = {"statistical_pct": 25.0, "velocity_pct": 25.0, "graph_topology_pct": 25.0, "bust_out_pct": 25.0}

        # Generate cryptographic ledger hash
        seed = f"{txn.txn_id}_{txn.amount}_{txn.timestamp}"
        ledger_h = txn.ledger_hash or ("0x" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16])
        audit_l = txn.audit_link or f"https://etherscan.io/tx/{ledger_h}"

        # Automatic Case Generation for Flagged / Blocked transactions
        if decision in ["FLAG_REVIEW", "BLOCK_IMMEDIATE"]:
            case_id = f"CASE-{abs(hash(txn.txn_id)) % 1000000:06d}"
            if decision == "BLOCK_IMMEDIATE":
                severity = "CRITICAL_INTERCEPT"
            elif is_smurfing:
                severity = "AML_STRUCTURING"
            elif is_bust_out:
                severity = "SYNTHETIC_BUSTOUT"
            else:
                severity = "REVIEW_REQUIRED"

            sar_status = "SAR_MANDATORY" if (decision == "BLOCK_IMMEDIATE" or is_smurfing or is_bust_out) else "NOT_REQUIRED"

            self.cases_store[case_id] = FraudCase(
                case_id=case_id,
                txn_id=txn.txn_id,
                severity=severity,
                sender_account=txn.sender_account,
                sender_name=txn.sender_name or txn.sender_account,
                amount=txn.amount,
                decision=decision,
                composite_score=composite,
                adverse_action_code=adverse_code,
                status="OPEN_INVESTIGATION",
                sar_filing_status=sar_status,
                created_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                investigator_notes=advice
            )

        return FraudEvaluationResult(
            txn_id=txn.txn_id,
            sender_account=txn.sender_account,
            sender_name=txn.sender_name or txn.sender_account,
            receiver_account=txn.receiver_account,
            receiver_name=txn.receiver_name or txn.receiver_account,
            amount=txn.amount,
            currency=txn.currency,
            category=txn.category or "Commercial Payment",
            purpose=txn.purpose or "Payment Remittance",
            composite_fraud_score=composite,
            risk_decision=decision,
            latency_ms=latency_ms,
            breakdown=[stat_res, vel_res, graph_res, bust_out_res],
            is_circular_ring_participant=is_ring,
            detected_cycle=detected_cycle,
            smurfing_cluster_detected=is_smurfing,
            synthetic_bustout_detected=is_bust_out,
            adverse_action_code=adverse_code,
            regulatory_reporting_advice=advice,
            factor_attribution=factor_attribution,
            evaluated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            ledger_hash=ledger_h,
            audit_link=audit_l
        )

    def get_metrics(self) -> SentinelMetrics:
        avg_lat = round(self.total_latency_ms / max(1, self.total_processed), 2)
        return SentinelMetrics(
            total_processed=self.total_processed,
            approved=self.approved_count,
            flagged=self.flagged_count,
            blocked=self.blocked_count,
            fraud_rings_detected=self.fraud_rings_count,
            aml_cases_opened=len(self.cases_store),
            avg_latency_ms=avg_lat
        )
