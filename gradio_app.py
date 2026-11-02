import os
import sys
import json
import time
import gradio as gr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.models.schemas import Transaction
from backend.engine.sentinel_orchestrator import FraudSentinelOrchestrator

sentinel = FraudSentinelOrchestrator()
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

def get_scenarios():
    scenarios = {}
    if os.path.exists(DATA_DIR):
        for f in os.listdir(DATA_DIR):
            if f.endswith(".json"):
                name = f.replace(".json", "").replace("_", " ").title()
                with open(os.path.join(DATA_DIR, f), "r", encoding="utf-8") as fl:
                    scenarios[name] = json.load(fl)
    return scenarios

SCENARIOS = get_scenarios()

def simulate_stream(scenario_name):
    try:
        txns = SCENARIOS.get(scenario_name, [])
        if not txns:
            if SCENARIOS:
                first_k = list(SCENARIOS.keys())[0]
                txns = SCENARIOS[first_k]
            else:
                return "⚠️ Scenario empty.", "No transactions evaluated.", ""

        results_table = []
        ring_alerts = []

        for t_data in txns:
            txn = Transaction(**t_data)
            res = sentinel.evaluate_transaction(txn)

            decision_color = "#10B981" if res.risk_decision == "APPROVE" else ("#F59E0B" if res.risk_decision == "FLAG_REVIEW" else "#EF4444")
            finding = res.breakdown[0].description
            for b in res.breakdown:
                if b.flagged:
                    finding = b.description
                    break

            results_table.append([
                res.txn_id,
                f"{res.sender_account} ➔ {res.receiver_account}",
                f"${res.amount:,.2f}",
                f"{res.composite_fraud_score}/100",
                res.risk_decision,
                f"{res.latency_ms} ms",
                finding
            ])

            if res.is_circular_ring_participant:
                cycle_str = " ➔ ".join(res.detected_cycle) if res.detected_cycle else f"{res.sender_account} ➔ {res.receiver_account}"
                ring_alerts.append(f"""
### 🚨 Coordinated Carousel Tax Fraud Ring Intercepted!
- **Triggering Transaction**: `{res.txn_id}` (${res.amount:,.2f})
- **Directed Graph Loop Topology**:  
  `{cycle_str}`
- **Composite Risk Rating**: `{res.composite_fraud_score}/100` | **Action**: `IMMEDIATE ACCOUNT FREEZE`
---
""")

        m = sentinel.get_metrics()
        kpi_md = f"""
### 📊 Live Telemetry KPIs
| Total Processed | Approved | Flagged (Review) | Blocked (Immediate) | Carousel Rings Detected | Average Latency |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **{m.total_processed}** | <b style='color:#10B981'>{m.approved}</b> | <b style='color:#F59E0B'>{m.flagged}</b> | <b style='color:#EF4444'>{m.blocked}</b> | <b style='color:#EC4899'>{m.fraud_rings_detected}</b> | <b style='color:#38BDF8'>{m.avg_latency_ms} ms</b> |
"""

        headers = ["Txn ID", "Remittance Flow", "Amount", "Score", "Decision", "Latency", "Primary Finding"]
        # Markdown table for results
        rows_md = ["| " + " | ".join(headers) + " |", "|:---" * len(headers) + "|"]
        for r in results_table:
            rows_md.append("| " + " | ".join(str(cell) for cell in r) + " |")

        table_md = "\n".join(rows_md)
        rings_md = "\n".join(ring_alerts) if ring_alerts else "✅ No circular remittance loops detected."

        return kpi_md, rings_md, table_md

    except Exception as exc:
        return (
            f"⚠️ **Simulation Error**: `{str(exc)}`",
            f"Error processing stream events: `{str(exc)}`",
            f"```\n{str(exc)}\n```"
        )

def manual_eval(sender, receiver, amount, channel):
    txn = Transaction(
        txn_id=f"MANUAL_{int(time.time())}",
        sender_account=sender,
        receiver_account=receiver,
        amount=float(amount),
        currency="USD",
        timestamp=time.time(),
        channel=channel,
        sender_country="US",
        ip_address="127.0.0.1"
    )
    res = sentinel.evaluate_transaction(txn)
    
    color = "#10B981" if res.risk_decision == "APPROVE" else ("#F59E0B" if res.risk_decision == "FLAG_REVIEW" else "#EF4444")
    out_md = f"""
### Decision: <span style='color:{color}; font-weight:bold;'>{res.risk_decision}</span> (Score: {res.composite_fraud_score}/100)
- **Decision Latency**: `{res.latency_ms} ms`
- **Statistical Outlier**: `{res.breakdown[0].risk_score}/100` ({res.breakdown[0].description})
- **Account Velocity**: `{res.breakdown[1].risk_score}/100` ({res.breakdown[1].description})
- **Graph Topology**: `{res.breakdown[2].risk_score}/100` ({res.breakdown[2].description})
- **Circular Ring Participant**: `{'YES (CRITICAL)' if res.is_circular_ring_participant else 'NO'}`
"""
    return out_md

with gr.Blocks(title="FraudSentinel AI | FinTech Intelligence") as demo:
    gr.Markdown("""
    # ⚡ Real-Time Fraud & Anomaly Sentinel
    ### High-Throughput Payment Fraud Engine with Directed Graph Topology & Online ML
    *Evaluates transactions with sub-5ms latency, catching circular invoicing, smurfing, and botnet bursts.*
    """)

    with gr.Tab("📡 Real-Time Stream Simulator"):
        with gr.Row():
            scenario_picker = gr.Dropdown(choices=list(SCENARIOS.keys()), value=list(SCENARIOS.keys())[0] if SCENARIOS else None, label="Select Transaction Stream Scenario")
            run_stream_btn = gr.Button("▶ Ingest & Evaluate Stream", variant="primary")

        telemetry_kpis = gr.Markdown("Click 'Ingest & Evaluate Stream' to run live benchmark.")

        with gr.Row():
            with gr.Column(scale=1):
                rings_output = gr.Markdown("### 🕸️ Graph Ring Alerts\n*Awaiting stream...*")
            with gr.Column(scale=2):
                table_output = gr.Markdown("### 📋 Event Stream Results\n*Awaiting stream...*")

        run_stream_btn.click(
            fn=simulate_stream,
            inputs=[scenario_picker],
            outputs=[telemetry_kpis, rings_output, table_output]
        )
        scenario_picker.change(
            fn=simulate_stream,
            inputs=[scenario_picker],
            outputs=[telemetry_kpis, rings_output, table_output]
        )

    with gr.Tab("🧪 Single Transaction Auditor"):
        with gr.Row():
            sender_in = gr.Textbox(value="ACC_ALPHA_CORP", label="Sender Account")
            receiver_in = gr.Textbox(value="ACC_BETA_SHELL", label="Receiver Account")
            amount_in = gr.Number(value=9980.0, label="Amount ($)")
            channel_in = gr.Dropdown(choices=["MOBILE_APP", "WEB", "API", "POS"], value="API", label="Channel")

        eval_btn = gr.Button("⚡ Audit Single Transaction", variant="primary")
        manual_output = gr.Markdown()

        eval_btn.click(
            fn=manual_eval,
            inputs=[sender_in, receiver_in, amount_in, channel_in],
            outputs=[manual_output]
        )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7863)

