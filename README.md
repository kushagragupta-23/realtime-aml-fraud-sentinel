<div align="center">

# 🛡️ AML Fraud Sentinel

**A real-time fraud and money-laundering monitor for payment streams, plus a machine-learning model trained and tested on 203,769 real Bitcoin transactions, with an honest look at where it breaks.**

[![CI](https://github.com/kushagragupta-23/realtime-aml-fraud-sentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/kushagragupta-23/realtime-aml-fraud-sentinel/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3b82f6.svg?logo=python&logoColor=white)](https://python.org)
[![Dataset: Elliptic](https://img.shields.io/badge/Dataset-Elliptic%20Bitcoin-7c3aed.svg)](https://www.kaggle.com/datasets/ellipticco/elliptic-data-set)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn-f7931e.svg?logo=scikitlearn&logoColor=white)](https://scikit-learn.org)

**[Demo](#demo)** · **[Results](#results)** · **[How it works](#how-it-works)** · **[Quick start](#quick-start)** · **[Interview Q&A](#interview-corner)** · [Full benchmark](results/elliptic_benchmark.md) · [Interview guide](docs/INTERVIEW_GUIDE.md)

</div>

<a id="demo"></a>
<p align="center"><img src="assets/demo.gif" alt="Demo: stream a carousel VAT-fraud scenario, see payments blocked with reason codes, open the analyst case queue and the network view of the ring" width="900"></p>

## In 30 seconds

- **Problem.** Money launderers hide in normal-looking payments: circular loops between shell companies, many small deposits into one "mule" account, payments just under the reporting limit.
- **What it does.** A streaming engine scores each payment with four detectors (unusual amount, burst speed, graph patterns, sudden credit exhaustion), blocks or flags it with reason codes, and opens a case for an analyst with a draft suspicious-activity report.
- **The ML part.** On the **Elliptic** dataset (203,769 real Bitcoin transactions, 4,545 labelled illicit), a gradient-boosting model trained on the past catches illicit transactions in the future with **F1 0.81**. The app's old graph rule scores **0.02** on the same data.
- **Honest result.** When a dark market shut down (time step 43), the criminals' behaviour changed and the model caught almost nothing. That is the most important lesson in the project: fraud models need drift monitoring and retraining.

## Results

![Left: F1 on illicit transactions, old graph rule 0.02, logistic regression 0.40, random forest 0.81, gradient boosting 0.81. Right: recall by time step falls to near zero after step 43 when a dark market shut down](assets/results.png)

Trained on time steps 1–34, tested on 35–49:

| Method | Precision | Recall | F1 (illicit) | Avg. precision |
|---|---|---|---|---|
| Old rule: fan-in or fan-out >= 3 | 0.02 | 0.04 | 0.02 | 0.06 |
| Logistic regression | 0.29 | 0.65 | 0.40 | 0.36 |
| Random forest | 0.93 | 0.72 | 0.81 | 0.78 |
| Gradient boosting (served by the API) | 0.93 | 0.72 | **0.81** | 0.80 |
| Gradient boosting + graph features | 0.94 | 0.72 | 0.82 | 0.81 |

<details>
<summary><b>Why did the old graph rule fail so badly?</b></summary>

"Three or more incoming or outgoing payments" sounds suspicious, but on real Bitcoin data most busy transactions are normal: 98% of what the rule flags is licit, and it misses 96% of illicit transactions. Hand-picked thresholds feel right and are rarely checked against data. That's why every claim here comes with a measured number.
</details>

<details>
<summary><b>Recall by time step: the dark-market shutdown</b></summary>

| Time step | Illicit transactions | Recall | F1 |
|---|---|---|---|
| 35 | 182 | 0.96 | 0.97 |
| 36 | 33 | 0.97 | 0.96 |
| 37 | 40 | 0.62 | 0.77 |
| 38 | 111 | 0.89 | 0.93 |
| 39 | 81 | 0.91 | 0.95 |
| 40 | 112 | 0.65 | 0.77 |
| 41 | 116 | 0.94 | 0.96 |
| 42 | 239 | 0.80 | 0.87 |
| 43 | 24 | 0.00 | 0.00 |
| 44 | 24 | 0.04 | 0.06 |
| 45 | 5 | 0.00 | 0.00 |
| 46 | 2 | 0.50 | 0.20 |
| 47 | 22 | 0.00 | 0.00 |
| 48 | 36 | 0.00 | 0.00 |
| 49 | 56 | 0.02 | 0.03 |

Up to step 42 the model catches most illicit transactions. From step 43 almost none. Weber et al. (2019), who released the dataset, saw the same collapse and linked it to a dark market closing. In production you would watch the score distribution and recall on newly confirmed cases, and retrain when they drift.
</details>

## How it works

![Architecture: ML pipeline on Elliptic, real-time rule detectors, case workbench and SAR drafts, and the drift finding](assets/architecture.png)

<details>
<summary><b>Click for the step-by-step flow (interactive diagram)</b></summary>

```mermaid
flowchart LR
    subgraph ML ["Machine learning on Elliptic (offline)"]
        E["203,769 Bitcoin transactions<br/>+ payment graph"] --> S["Time split<br/>train 1-34, test 35-49"]
        S --> M["Rule vs LR vs RF vs boosting"]
        M --> SV["Served model<br/>checksum-verified"]
    end
    subgraph RT ["Real-time payment stream"]
        T["Payment"] --> D["4 detectors:<br/>outlier, velocity,<br/>graph, bust-out"]
        D --> SC{"Score 0-100<br/>+ reason codes"}
        SC -->|"< 40"| OK["Approve"]
        SC -->|"40-75"| RV["Review"]
        SC -->|"≥ 75 or ring"| BL["Block"]
        RV --> C["Analyst case"]
        BL --> C
        C --> SAR["SAR draft"]
    end
    SV --> API["POST /api/v1/ml/score"]
```
</details>

![Network view: the four shell companies passing money in a circle](assets/ss-topology.png)

## Quick start

```bash
git clone https://github.com/kushagragupta-23/realtime-aml-fraud-sentinel && cd realtime-aml-fraud-sentinel
pip install -r requirements.txt
python run.py       # dashboard at http://127.0.0.1:8003 (API docs at /docs)
```

<details>
<summary><b>More commands: tests and reproducing the benchmark</b></summary>

```bash
pytest              # 22 tests, including the shipped model and its benchmark

# Download Elliptic from Kaggle, then:
pip install -r requirements-ml.txt
ELLIPTIC_DIR=/path/to/elliptic python -m ml.train_elliptic   # about 1 minute on a laptop
```
</details>

![Dashboard: a circular VAT-fraud ring caught in a payment stream](assets/ss-dashboard.png)

## Interview corner

<details><summary><b>Why a time-based split instead of a random split?</b></summary>

Fraud detection always predicts the future from the past. A random split lets the model see transactions from the same week in training and test, which inflates scores. Training on steps 1–34 and testing on 35–49 is the honest setting, and it is the one that exposed the dark-market drift.
</details>

<details><summary><b>Why F1 on the illicit class and average precision, not accuracy?</b></summary>

Only about 1 in 10 labelled transactions is illicit, so predicting "licit" for everything is roughly 90% accurate and useless. F1 balances catching fraud (recall) with not drowning analysts in false alarms (precision). Average precision summarises the whole precision-recall curve, independent of the 0.5 cut-off.
</details>

<details><summary><b>Did graph features help?</b></summary>

A little: adding in/out degree and the average features of neighbouring transactions lifts F1 from 0.814 to 0.818. Elliptic already includes 72 neighbourhood-aggregated features, which is why the gain is small. The served model skips them, so the API takes only the 166 original features.
</details>

<details><summary><b>Is it safe to load a pickled model?</b></summary>

Loading a pickle can run code. The API refuses to load the model unless its SHA-256 matches the value recorded at training time, and a test proves a tampered file is rejected.
</details>

<details><summary><b>Why isn't the ML model scoring the live payment stream?</b></summary>

Elliptic's features are anonymised Bitcoin statistics; the payment stream has accounts, amounts and devices. A model only works on the features it was trained on. The next step is to train on labelled card or bank data (for example IBM's synthetic AML dataset) so the stream gets a learned score too.
</details>

More questions, a 60-second pitch and the limitations: **[docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md)**.

## API and project structure

<details>
<summary><b>API endpoints</b></summary>

| Method | Endpoint | What it does |
|---|---|---|
| `POST` | `/api/v1/evaluate` | Score one payment: decision, 0–100 score, reason codes, latency |
| `POST` | `/api/v1/stream-batch` | Score a list of payments in order |
| `POST` | `/api/v1/ml/score` | Elliptic model: illicit probability for rows of 166 features |
| `GET` | `/api/v1/ml/benchmark` | The Elliptic benchmark results |
| `GET` | `/api/v1/cases` · `POST /api/v1/cases/{id}/resolve` | Analyst case workbench |
| `GET` | `/api/v1/cases/{id}/export-sar` | Draft suspicious-activity report |
| `GET` | `/api/v1/topology/graph` | Payment network for the graph view |
</details>

<details>
<summary><b>Where the code lives</b></summary>

```
ml/elliptic_data.py              load + verify Elliptic, build graph features, time split
ml/train_elliptic.py             benchmark rule / LR / RF / boosting, save the served model
backend/engine/elliptic_model.py checksum-verified model loading and scoring
backend/engine/                  real-time detectors: statistical, velocity, graph, bust-out
backend/api/routes.py            FastAPI endpoints
results/elliptic_benchmark.md    full benchmark report
tests/                           22 tests (CI on every push)
```
</details>

## Built with

`Python` · `scikit-learn` · `NetworkX` · `NumPy` · `pandas` · `FastAPI` · `Gradio` · `pytest` · `ruff` · `GitHub Actions`

## Limitations and next steps

- The real-time detectors are hand-set rules and are not validated on labelled payment data; only the Elliptic model is measured.
- The model fails after the step-43 behaviour change; it needs drift monitoring and retraining.
- A graph neural network (GCN, GAT) is the natural next experiment on Elliptic, compared on the same split.
- SAR text is a draft for a human compliance officer, not a filing.

## License

MIT © [Kushagra Gupta](https://github.com/kushagragupta-23). The Elliptic dataset (Weber et al., 2019) is not redistributed; download it from Kaggle.

## More projects by Kushagra

| Project | What it shows |
|---|---|
| [RAG assistant with access control](https://github.com/kushagragupta-23/rag-assistant-golden-dataset) | Hybrid search (BM25 + embeddings), Qdrant, a corrective agent, 10,570-question benchmark |
| [Contract risk redlining](https://github.com/kushagragupta-23/contract-risk-redlining-intelligence) | Clause classifier trained on 510 lawyer-labelled contracts (CUAD), honest F1 vs rules |
| [AML fraud sentinel](https://github.com/kushagragupta-23/realtime-aml-fraud-sentinel) | Fraud models on 203,769 real Bitcoin transactions, time-based split, concept drift |
