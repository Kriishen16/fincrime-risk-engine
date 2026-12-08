from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SQL_PATH = BASE_DIR / "sql" / "risk_rules.sql"


def run_sql_rules() -> pd.DataFrame:
    tx_path = DATA_DIR / "transactions.csv"
    if not tx_path.exists():
        raise FileNotFoundError("Run src/generate_data.py first to create data/transactions.csv")

    df = pd.read_csv(tx_path)
    conn = sqlite3.connect(":memory:")
    df.to_sql("transactions", conn, index=False, if_exists="replace")

    sql_query = SQL_PATH.read_text(encoding="utf-8")
    enriched = pd.read_sql_query(sql_query, conn)
    conn.close()

    enriched["sql_rule_hits"] = (
        enriched["rule_high_risk_corridor"]
        + enriched["rule_ato_signal"]
        + enriched["rule_smurfing_signal"]
        + enriched["rule_mule_velocity"]
    )
    enriched["sql_rule_flag"] = (enriched["sql_rule_hits"] >= 1).astype(int)

    out_path = DATA_DIR / "sql_scored_transactions.csv"
    enriched.to_csv(out_path, index=False)
    print(f"SQL rule engine completed -> {out_path}")
    print(f"SQL flagged transactions: {enriched['sql_rule_flag'].sum()} / {len(enriched)}")
    return enriched


if __name__ == "__main__":
    run_sql_rules()