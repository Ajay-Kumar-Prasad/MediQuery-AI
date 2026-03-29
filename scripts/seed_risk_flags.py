"""
scripts/seed_risk_flags.py
--------------------------
Populates the custom risk_flags table with auto-detected flags
based on rules applied to the loaded patient data.

Flag types generated:
  - overdue_checkup  : patients with no visit in the last 6 months
  - polypharmacy     : patients with 3+ active medications
  - chronic          : patients diagnosed with a chronic condition
  - high_risk        : patients with a severe diagnosis AND age > 60

Usage:
    python scripts/seed_risk_flags.py \
        --host <ALLOYDB_IP> \
        --password <PASSWORD>
"""

import argparse
import sys
import os

import psycopg2
from psycopg2.extras import execute_values

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config.db_config import DB_CONFIG


# ── CLI arguments ─────────────────────────────────────────────────────────────
def parse_args():
    p = argparse.ArgumentParser(description="Seed risk_flags table")
    p.add_argument("--host",     default=None)
    p.add_argument("--password", default=None)
    p.add_argument("--port",     default=None)
    return p.parse_args()


# ── Connection ────────────────────────────────────────────────────────────────
def get_connection(args):
    cfg = DB_CONFIG.copy()
    if args.host:     cfg["host"]     = args.host
    if args.password: cfg["password"] = args.password
    if args.port:     cfg["port"]     = int(args.port)
    print(f"Connecting to AlloyDB at {cfg['host']}:{cfg['port']} ...")
    return psycopg2.connect(**cfg)


# ── Flag generation queries ───────────────────────────────────────────────────

OVERDUE_CHECKUP_SQL = """
    SELECT DISTINCT p.patient_id,
           'overdue_checkup' AS flag_type,
           'No hospital visit recorded in the last 6 months.' AS description
    FROM patients p
    JOIN visits v ON v.patient_id = p.patient_id
    GROUP BY p.patient_id
    HAVING MAX(v.visit_date) < CURRENT_DATE - INTERVAL '6 months'
"""

POLYPHARMACY_SQL = """
    SELECT p.patient_id,
           'polypharmacy' AS flag_type,
           'Patient has ' || COUNT(m.med_id) || ' active medications.' AS description
    FROM patients p
    JOIN medications m ON m.patient_id = p.patient_id
    WHERE m.end_date IS NULL OR m.end_date > CURRENT_DATE
    GROUP BY p.patient_id
    HAVING COUNT(m.med_id) >= 3
"""

CHRONIC_SQL = """
    SELECT DISTINCT p.patient_id,
           'chronic' AS flag_type,
           'Diagnosed with chronic condition: ' || d.condition_name AS description
    FROM patients p
    JOIN visits v ON v.patient_id = p.patient_id
    JOIN diagnoses d ON d.visit_id = v.visit_id
    WHERE d.condition_name ILIKE ANY(ARRAY[
        '%diabetes%', '%hypertension%', '%asthma%',
        '%arthritis%', '%chronic%', '%cancer%', '%obesity%'
    ])
"""

HIGH_RISK_SQL = """
    SELECT DISTINCT p.patient_id,
           'high_risk' AS flag_type,
           'Patient over 60 with severe diagnosis: ' || d.condition_name AS description
    FROM patients p
    JOIN visits v ON v.patient_id = p.patient_id
    JOIN diagnoses d ON d.visit_id = v.visit_id
    WHERE d.severity = 'severe'
      AND p.age > 60
"""


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    args = parse_args()

    print("\n=== MediQuery AI — Risk Flag Seeder ===\n")

    conn = get_connection(args)
    cur = conn.cursor()

    # Clear existing flags
    cur.execute("DELETE FROM risk_flags")
    print("Cleared existing risk_flags.")

    total = 0

    for label, sql in [
        ("overdue_checkup", OVERDUE_CHECKUP_SQL),
        ("polypharmacy",    POLYPHARMACY_SQL),
        ("chronic",         CHRONIC_SQL),
        ("high_risk",       HIGH_RISK_SQL),
    ]:
        cur.execute(sql)
        rows = cur.fetchall()
        if rows:
            insert_rows = [(r[0], r[1], r[2]) for r in rows]
            execute_values(cur,
                """INSERT INTO risk_flags (patient_id, flag_type, description)
                   VALUES %s""",
                insert_rows
            )
            print(f"  [{label}] Inserted {len(insert_rows)} flags.")
            total += len(insert_rows)
        else:
            print(f"  [{label}] No patients matched.")

    conn.commit()
    cur.close()
    conn.close()

    print(f"\n✓ Risk flag seeding complete. Total flags inserted: {total}\n")


if __name__ == "__main__":
    main()