# Interview guide

[← Back to README](../README.md)

## 60-second pitch

> "This is a fraud and anti-money-laundering monitor. The real-time part scores each payment with four detectors (unusual amount, burst speed, graph patterns like circular payments between shell companies, and sudden credit exhaustion) and opens an analyst case with a draft suspicious-activity report. The part I'm proudest of is the evaluation. I tested the project's own graph rule on Elliptic, 203,769 real Bitcoin transactions with 4,545 labelled illicit, and it scored F1 0.02. A gradient-boosting model trained on the first 34 time steps and tested on the next 15 scores 0.81. Then I looked at recall per time step: after a dark market shut down at step 43, the model catches almost nothing. So the real lesson is drift: fraud models need monitoring and retraining, not just a good test score."

**Numbers to remember:** 203,769 transactions, 234,355 flows, 4,545 illicit / 42,019 licit. Train 29,894 (steps 1–34), test 16,670 (steps 35–49, 1,083 illicit). F1: rule 0.02, logistic regression 0.41, random forest 0.81, boosting 0.81 (+graph 0.82). Recall drops from 0.62–0.97 (steps 35–42) to near 0 after step 43.

## Design choices

**Why Elliptic?** It's the best-known public AML dataset with real transactions, real labels and a graph, so results compare directly with published work (Weber et al., 2019 report random forest F1 ≈ 0.79 on the same split).

**Why tree models beat logistic regression?** The features are anonymised, skewed, and interact in non-linear ways; trees handle that without scaling or feature engineering. Logistic regression gets high recall but very low precision.

**Why keep the rule engine?** Rules give instant, explainable decisions and reason codes, which regulators expect, and they work on the payment fields the stream has. But they must be measured; the one rule I could test on real data did not work.

**Why a checksum on the model file?** Loading a pickle can execute code. The API refuses a model file whose SHA-256 doesn't match the training record.

## Questions to expect

- **How would you handle the drift?** Track the share of transactions flagged and recall on newly confirmed cases per week; alert on a drop; retrain on recent labels; keep rules as a safety net for new patterns.
- **What about class imbalance?** Report illicit-class F1 and average precision, not accuracy; tune the threshold to the analysts' capacity (how many alerts they can review per day).
- **Would a graph neural network help?** It's the next experiment. The Elliptic paper found GCNs alone did worse than random forest, but combining learned graph embeddings with the raw features helped; I'd compare on the same split.
- **What does a false positive cost vs a false negative?** A false positive costs analyst time and customer friction; a false negative can mean a regulatory fine. That trade-off sets the threshold.

## Limitations

- The real-time detectors are hand-set rules, not validated on labelled payment data.
- The Elliptic model can't score the live stream, because its features are anonymised Bitcoin statistics.
- Average precision 0.80 is on the test period overall; it collapses after the step-43 shift.
