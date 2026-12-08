from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def generate_transactions(n_users: int = 400, n_tx: int = 8000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    user_ids = [f"USR_{i:04d}" for i in range(1, n_users + 1)]
    home_countries = rng.choice(["MY", "SG", "ID", "TH", "PH", "GB", "AU"], size=n_users, p=[0.30, 0.20, 0.15, 0.10, 0.10, 0.08, 0.07])
    user_home_map = dict(zip(user_ids, home_countries))
    user_base_amt = {u: float(np.round(rng.uniform(80, 1800), 2)) for u in user_ids}
    user_device_map = {u: f"DEV_{idx:04d}_A" for idx, u in enumerate(user_ids, start=1)}

    start_ts = pd.Timestamp("2026-10-01 00:00:00")
    offsets_minutes = np.sort(rng.integers(0, 60 * 24 * 30, size=n_tx))
    timestamps = [start_ts + pd.Timedelta(minutes=int(m)) for m in offsets_minutes]

    chosen_users = rng.choice(user_ids, size=n_tx)
    tx_types = rng.choice(["P2P_TRANSFER", "CRYPTO_WITHDRAWAL", "WALLET_TOPUP", "MERCHANT_PAY"], size=n_tx, p=[0.40, 0.25, 0.20, 0.15])

    rows = []
    for idx in range(n_tx):
        u = chosen_users[idx]
        home = user_home_map[u]
        base = user_base_amt[u]
        amt = float(np.round(rng.lognormal(mean=np.log(base), sigma=0.45), 2))
        amt = max(10.0, min(amt, 25000.0))

        is_new_device = int(rng.random() < 0.06)
        device_id = f"DEV_{u[-4:]}_NEW_{rng.integers(10, 99)}" if is_new_device else user_device_map[u]
        ip_country = home if rng.random() < 0.88 else str(rng.choice(["MY", "SG", "GB", "US", "AE", "HK"]))
        counterparty_id = f"CP_{rng.integers(1, 1500):04d}"

        rows.append({
            "tx_id": f"TX_{idx + 1:06d}",
            "user_id": u,
            "counterparty_id": counterparty_id,
            "timestamp": timestamps[idx],
            "tx_type": tx_types[idx],
            "amount_usd": amt,
            "ip_country": ip_country,
            "home_country": home,
            "device_id": device_id,
            "is_new_device": is_new_device,
            "typology": "normal",
            "is_fraud": 0,
        })

    df = pd.DataFrame(rows)

    smurf_users = rng.choice(user_ids, size=18, replace=False)
    for u in smurf_users:
        base_time = start_ts + pd.Timedelta(hours=int(rng.integers(24, 650)))
        for k in range(3):
            tx_idx = rng.integers(0, len(df))
            df.loc[tx_idx, "user_id"] = u
            df.loc[tx_idx, "timestamp"] = base_time + pd.Timedelta(minutes=k * 25)
            df.loc[tx_idx, "tx_type"] = "CRYPTO_WITHDRAWAL"
            df.loc[tx_idx, "amount_usd"] = float(np.round(rng.uniform(9100, 9850), 2))
            df.loc[tx_idx, "is_new_device"] = 0
            df.loc[tx_idx, "typology"] = "smurfing_structuring"
            df.loc[tx_idx, "is_fraud"] = 1

    ato_indices = rng.choice(df.index, size=45, replace=False)
    for idx in ato_indices:
        u = df.loc[idx, "user_id"]
        df.loc[idx, "tx_type"] = "CRYPTO_WITHDRAWAL"
        df.loc[idx, "amount_usd"] = float(np.round(rng.uniform(4500, 22000), 2))
        df.loc[idx, "is_new_device"] = 1
        df.loc[idx, "device_id"] = f"ATO_DEV_{rng.integers(100, 999)}"
        df.loc[idx, "ip_country"] = str(rng.choice(["RU", "NG", "VN", "RO", "BR"]))
        df.loc[idx, "typology"] = "ato_drain"
        df.loc[idx, "is_fraud"] = 1

    mule_users = rng.choice(user_ids, size=15, replace=False)
    for u in mule_users:
        base_time = start_ts + pd.Timedelta(hours=int(rng.integers(30, 680)))
        for k in range(4):
            tx_idx = rng.integers(0, len(df))
            df.loc[tx_idx, "user_id"] = u
            df.loc[tx_idx, "counterparty_id"] = f"MULE_CP_{u[-4:]}_{k}"
            df.loc[tx_idx, "timestamp"] = base_time + pd.Timedelta(minutes=k * 10)
            df.loc[tx_idx, "tx_type"] = "P2P_TRANSFER"
            df.loc[tx_idx, "amount_usd"] = float(np.round(rng.uniform(1200, 4800), 2))
            df.loc[tx_idx, "typology"] = "mule_fan_out"
            df.loc[tx_idx, "is_fraud"] = 1

    corridor_indices = rng.choice(df.index, size=35, replace=False)
    for idx in corridor_indices:
        df.loc[idx, "tx_type"] = "CRYPTO_WITHDRAWAL"
        df.loc[idx, "amount_usd"] = float(np.round(rng.uniform(2500, 14000), 2))
        df.loc[idx, "ip_country"] = str(rng.choice(["KP", "IR", "MM", "SY"]))
        df.loc[idx, "typology"] = "high_risk_corridor"
        df.loc[idx, "is_fraud"] = 1

    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


if __name__ == "__main__":
    transactions = generate_transactions()
    out_path = DATA_DIR / "transactions.csv"
    transactions.to_csv(out_path, index=False)
    print(f"Generated {len(transactions)} transactions -> {out_path}")
    print("Fraud breakdown:\n", transactions["typology"].value_counts())