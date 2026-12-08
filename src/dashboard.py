from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="FinCrime & P2P Risk Triage Engine", layout="wide")

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "final_risk_triage.csv"


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


st.title("Crypto & P2P Transaction Anomaly & Risk Triage Engine")
st.caption("Hybrid SQL Velocity Rules + Isolation Forest + Explainable Reason Codes + HITL Governance")

if not DATA_PATH.exists():
    st.error("Missing data/final_risk_triage.csv. Run generate_data.py, sql_rule_engine.py, and detect_anomalies.py first.")
    st.stop()

df = load_data(DATA_PATH)

st.sidebar.header("Filter Alerts")
selected_tiers = st.sidebar.multiselect("Risk Tier", ["HIGH", "MEDIUM", "LOW"], default=["HIGH", "MEDIUM"])
selected_typologies = st.sidebar.multiselect(
    "Simulated Typology",
    sorted(df["typology"].unique()),
    default=sorted(df["typology"].unique()),
)
hitl_only = st.sidebar.checkbox("Show HITL Required Only", value=True)

filtered = df[
    df["risk_tier"].isin(selected_tiers)
    & df["typology"].isin(selected_typologies)
]
if hitl_only:
    filtered = filtered[filtered["hitl_required"]]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Transactions", f"{len(df):,}")
c2.metric("HIGH Risk Alerts", f"{(df['risk_tier'] == 'HIGH').sum():,}")
c3.metric("MEDIUM Risk Alerts", f"{(df['risk_tier'] == 'MEDIUM').sum():,}")
c4.metric("HITL Pending Queue", f"{df['hitl_required'].sum():,}")

col_left, col_right = st.columns(2)

with col_left:
    tier_counts = df["risk_tier"].value_counts().reset_index()
    tier_counts.columns = ["risk_tier", "count"]
    fig_tier = px.bar(tier_counts, x="risk_tier", y="count", color="risk_tier", title="Transactions by Risk Tier")
    st.plotly_chart(fig_tier, use_container_width=True)

with col_right:
    typ_counts = df[df["typology"] != "normal"]["typology"].value_counts().reset_index()
    typ_counts.columns = ["typology", "count"]
    fig_typ = px.bar(typ_counts, x="typology", y="count", color="typology", title="Simulated Fraud Typology Volume")
    st.plotly_chart(fig_typ, use_container_width=True)

st.subheader("Investigator Triage Queue")
display_cols = [
    "tx_id",
    "user_id",
    "tx_type",
    "amount_usd",
    "hybrid_risk_score",
    "risk_tier",
    "recommended_action",
    "hitl_status",
    "reason_codes",
]
st.dataframe(filtered[display_cols].sort_values("hybrid_risk_score", ascending=False), use_container_width=True, height=320)

st.subheader("Draft SAR / Investigation Note Preview (HITL Guardrail)")
if not filtered.empty:
    chosen_tx = st.selectbox("Select Transaction ID", filtered["tx_id"].tolist())
    row = filtered[filtered["tx_id"] == chosen_tx].iloc[0]
    st.info(row["sar_draft_note"])
    st.write(f"**Governance Tag:** `{row['model_governance_tag']}` | **HITL Required:** `{row['hitl_required']}`")