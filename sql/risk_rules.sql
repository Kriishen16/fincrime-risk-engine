WITH tx_enriched AS (
    SELECT
        t.tx_id,
        t.user_id,
        t.counterparty_id,
        t.timestamp,
        t.tx_type,
        t.amount_usd,
        t.ip_country,
        t.home_country,
        t.device_id,
        t.is_new_device,
        t.typology,
        t.is_fraud,
        COUNT(*) OVER (
            PARTITION BY t.user_id
            ORDER BY JULIANDAY(t.timestamp)
            RANGE BETWEEN 0.083333 PRECEDING AND CURRENT ROW
        ) AS tx_count_2h,
        SUM(t.amount_usd) OVER (
            PARTITION BY t.user_id
            ORDER BY JULIANDAY(t.timestamp)
            RANGE BETWEEN 0.083333 PRECEDING AND CURRENT ROW
        ) AS sum_usd_2h,
        (
            SELECT COUNT(DISTINCT t2.counterparty_id)
            FROM transactions t2
            WHERE t2.user_id = t.user_id
              AND JULIANDAY(t2.timestamp) BETWEEN JULIANDAY(t.timestamp) - 0.041667 AND JULIANDAY(t.timestamp)
        ) AS distinct_cp_1h
    FROM transactions t
)
SELECT
    *,
    CASE
        WHEN ip_country IN ('KP', 'IR', 'MM', 'SY') THEN 1
        ELSE 0
    END AS rule_high_risk_corridor,
    CASE
        WHEN is_new_device = 1 AND ip_country != home_country AND amount_usd >= 4000 THEN 1
        ELSE 0
    END AS rule_ato_signal,
    CASE
        WHEN tx_count_2h >= 3 AND amount_usd BETWEEN 8500 AND 9999.99 THEN 1
        ELSE 0
    END AS rule_smurfing_signal,
    CASE
        WHEN distinct_cp_1h >= 3 AND sum_usd_2h >= 4000 THEN 1
        ELSE 0
    END AS rule_mule_velocity
FROM tx_enriched;