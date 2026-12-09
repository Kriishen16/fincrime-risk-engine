# Crypto & P2P Transaction Anomaly Detection & Explainable Risk Triage Engine

An end-to-end financial crime and risk triage prototype combining **SQL rolling velocity rules**, **Isolation Forest anomaly scoring**, **explainable reason codes**, and **Human-in-the-Loop (HITL) governance** for P2P and crypto transaction monitoring.

## Key Results (Simulated Dataset)
* **8,000** synthetic P2P and crypto transactions generated across 400 accounts with 4 injected fraud/AML typologies (`smurfing_structuring`, `ato_drain`, `mule_fan_out`, `high_risk_corridor`).
* **130** deterministic alerts triggered via SQL rolling-window rules (`2h` velocity, `1h` distinct counterparty fan-out, structuring thresholds, and high-risk jurisdictions).
* **92 HIGH** and **38 MEDIUM** risk alerts prioritized via a hybrid scoring engine, capturing **66.7% (128/192)** of injected fraud cases while routing all escalated alerts to mandatory **HITL analyst sign-off**.

* ## Dashboard Preview

### Risk Triage Overview & Typology Breakdown
![Dashboard Overview](dashboard-overview.png)

### Investigator Triage Queue & Draft SAR Note (HITL Guardrail)
![Investigator Triage Queue](dashboard-triage.png)

## Architecture & Workflow
1. **Data Synthesis (`src/generate_data.py`)**: Generates realistic P2P/crypto transaction logs and injects behavioral fraud typologies.
2. **SQL Rule Engine (`sql/risk_rules.sql`, `src/sql_rule_engine.py`)**: Executes CTEs and rolling time-window aggregations in SQLite to compute velocity metrics and deterministic rule hits.
3. **Anomaly Detection & HITL Governance (`src/detect_anomalies.py`)**: Combines SQL rule signals with user-baseline spend ratios and an **Isolation Forest** model (`scikit-learn`) to produce a `hybrid_risk_score`, plain-English `reason_codes`, draft SAR notes, and governance audit tags.
4. **Investigator Triage Dashboard (`src/dashboard.py`)**: Interactive **Streamlit** + **Plotly** application for filtering alerts by risk tier, typology, and HITL status, and reviewing draft SAR narratives.

## Quick Start
```bash
pip install -r requirements.txt
python src/generate_data.py
python src/sql_rule_engine.py
python src/detect_anomalies.py
streamlit run src/dashboard.py
