from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def build_reason_codes(row: pd.Series) -> str:
    reasons = []
    if row["rule_high_risk_corridor"] == 1:
        reasons.append(f"High-risk jurisdiction IP ({row['ip_country']})")
    if row["rule_ato_signal"] == 1:
        reasons.append(f"New device + foreign IP ({row['ip_country']} vs home {row['home_country']}) + high amount")
    if row["rule_smurfing_signal"] == 1:
        reasons.append(f"Structuring pattern: {int(row['tx_count_2h'])} txs in 2h near $10k threshold")
    if row["rule_mule_velocity"] == 1:
        reasons.append(f"Mule velocity: {int(row['distinct_cp_1h'])} distinct counterparties in 1h")
    if row["amt_to_user_avg_ratio"] >= 3.0:
        reasons.append(f"Amount is {row['amt_to_user_avg_ratio']:.1f}x user baseline")
    if row["ml_anomaly_flag"] == 1 and not reasons:
        reasons.append("Multi-feature statistical outlier via Isolation Forest")
    return " | ".join(reasons) if reasons else "Within normal behavioral baseline"


def draft_sar_note(row: pd.Series) -> str:
    if row["risk_tier"] == "LOW":
        return "No SAR escalation required; standard monitoring."
    return (
        f"[DRAFT SAR - PENDING ANALYST SIGN-OFF] Alert {row['tx_id']} for user {row['user_id']} "
        f"({row['tx_type']}, USD {row['amount_usd']:,.2f} on {row['timestamp']}). "
        f"Key indicators: {row['reason_codes']}. "
        f"Recommended action: {row['recommended_action']}."
    )


def score_transactions() -> pd.DataFrame:
    in_path = DATA_DIR / "sql_scored_transactions.csv"
    if not in_path.exists():
        raise FileNotFoundError("Run src/sql_rule_engine.py first to create data/sql_scored_transactions.csv")

    df = pd.read_csv(in_path)
    user_avg = df.groupby("user_id")["amount_usd"].transform("mean").replace(0, 1.0)
    df["amt_to_user_avg_ratio"] = df["amount_usd"] / user_avg
    df["foreign_ip_flag"] = (df["ip_country"] != df["home_country"]).astype(int)

    feature_cols = [
        "amount_usd",
        "amt_to_user_avg_ratio",
        "tx_count_2h",
        "sum_usd_2h",
        "distinct_cp_1h",
        "is_new_device",
        "foreign_ip_flag",
    ]

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[feature_cols].fillna(0.0))

    iso = IsolationForest(n_estimators=150, contamination=0.03, random_state=42)
    preds = iso.fit_predict(X_scaled)
    raw_scores = -iso.decision_function(X_scaled)

    min_s, max_s = raw_scores.min(), raw_scores.max()
    ml_norm = (raw_scores - min_s) / (max_s - min_s + 1e-9)

    df["ml_anomaly_score"] = np.round(ml_norm, 4)
    df["ml_anomaly_flag"] = (preds == -1).astype(int)

    rule_component = np.minimum(df["sql_rule_hits"] * 0.35, 0.65)
    df["hybrid_risk_score"] = np.round(np.minimum(rule_component + 0.35 * df["ml_anomaly_score"], 1.0), 4)

    df["risk_tier"] = np.where(
        df["hybrid_risk_score"] >= 0.65,
        "HIGH",
        np.where(df["hybrid_risk_score"] >= 0.35, "MEDIUM", "LOW"),
    )

    df["recommended_action"] = np.where(
        df["risk_tier"] == "HIGH",
        "HOLD_AND_ESCALATE_INVESTIGATION",
        np.where(df["risk_tier"] == "MEDIUM", "STEP_UP_AUTH_AND_REVIEW", "ALLOW"),
    )

    df["hitl_required"] = df["risk_tier"].isin(["HIGH", "MEDIUM"])
    df["hitl_status"] = np.where(df["hitl_required"], "PENDING_ANALYST_REVIEW", "AUTO_CLEARED")
    df["model_governance_tag"] = "HYBRID_RISK_V1_HITL_ENFORCED"

    df["reason_codes"] = df.apply(build_reason_codes, axis=1)
    df["sar_draft_note"] = df.apply(draft_sar_note, axis=1)

    out_path = DATA_DIR / "final_risk_triage.csv"
    df.to_csv(out_path, index=False)

    print(f"Anomaly scoring & HITL triage complete -> {out_path}")
    print("Risk Tier counts:\n", df["risk_tier"].value_counts())

    fraud_df = df[df["is_fraud"] == 1]
    captured = fraud_df["risk_tier"].isin(["HIGH", "MEDIUM"]).mean() * 100
    print(f"Injected fraud captured (HIGH/MEDIUM): {captured:.1f}% ({fraud_df['risk_tier'].isin(['HIGH', 'MEDIUM']).sum()}/{len(fraud_df)})")
    return df


if __name__ == "__main__":
    score_transactions()