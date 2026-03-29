"""
scripts/load_data.py
--------------------
Loads the Kaggle Healthcare Dataset CSV into AlloyDB.
Splits the single CSV into the 4 core tables:
  patients, visits, diagnoses, medications

Usage:
    python scripts/load_data.py \
        --csv healthcare_dataset.csv \
        --host <ALLOYDB_IP> \
        --password <PASSWORD>
"""

import argparse
import sys
import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config.db_config import DB_CONFIG


# ── CLI arguments ─────────────────────────────────────────────────────────────
def parse_args():
    p = argparse.ArgumentParser(description="Load Kaggle Healthcare CSV into AlloyDB")
    p.add_argument("--csv",      required=True,  help="Path to healthcare_dataset.csv")
    p.add_argument("--host",     default=None,   help="AlloyDB host IP (overrides config)")
    p.add_argument("--password", default=None,   help="AlloyDB password (overrides config)")
    p.add_argument("--port",     default=None,   help="AlloyDB port (default 5432)")
    p.add_argument("--truncate", action="store_true", help="Truncate tables before loading")
    return p.parse_args()


# ── Connection helper ─────────────────────────────────────────────────────────
def get_connection(args):
    cfg = DB_CONFIG.copy()
    if args.host:     cfg["host"]     = args.host
    if args.password: cfg["password"] = args.password
    if args.port:     cfg["port"]     = int(args.port)
    print(f"Connecting to AlloyDB at {cfg['host']}:{cfg['port']} ...")
    return psycopg2.connect(**cfg)


# ── Data cleaning helpers ─────────────────────────────────────────────────────
def clean_str(val, maxlen=None):
    if pd.isna(val):
        return None
    s = str(val).strip()
    if maxlen:
        s = s[:maxlen]
    return s or None


def clean_date(val):
    if pd.isna(val):
        return None
    try:
        return pd.to_datetime(val).date()
    except Exception:
        return None


def clean_int(val):
    try:
        return int(val)
    except Exception:
        return None


# ── Map Kaggle columns to schema ──────────────────────────────────────────────
#
# Kaggle CSV columns:
#   Name, Age, Gender, Blood Type, Medical Condition, Date of Admission,
#   Doctor, Hospital, Insurance Provider, Billing Amount,
#   Room Number, Admission Type, Discharge Date, Medication, Test Results
#
def build_dataframes(df):
    print(f"  Loaded {len(df)} rows from CSV.")

    # ── patients ──────────────────────────────────────────────────────────────
    patients = df[["Name", "Age", "Gender", "Blood Type"]].copy()
    patients.columns = ["name", "age", "gender", "blood_type"]
    patients = patients.drop_duplicates(subset=["name"]).reset_index(drop=True)
    patients["patient_id"] = range(1, len(patients) + 1)
    patients["dob"] = None  # not in dataset
    print(f"  Built patients table: {len(patients)} unique patients.")

    # ── name → patient_id lookup ──────────────────────────────────────────────
    name_to_id = dict(zip(patients["name"], patients["patient_id"]))
    df["patient_id"] = df["Name"].map(name_to_id)

    # ── visits ────────────────────────────────────────────────────────────────
    visits = df[["patient_id", "Date of Admission", "Doctor", "Hospital"]].copy()
    visits.columns = ["patient_id", "visit_date", "doctor", "department"]
    visits["visit_date"] = pd.to_datetime(visits["visit_date"], errors="coerce").dt.date
    # Use Hospital as department (closest available column)
    visits["notes"] = df["Admission Type"].apply(
        lambda x: f"Admission type: {x}" if pd.notna(x) else None
    )
    visits = visits.reset_index(drop=True)
    visits["visit_id"] = range(1, len(visits) + 1)
    print(f"  Built visits table:   {len(visits)} visit records.")

    # ── diagnoses ─────────────────────────────────────────────────────────────
    diagnoses = pd.DataFrame({
        "visit_id":       visits["visit_id"],
        "icd_code":       None,   # not in dataset
        "condition_name": df["Medical Condition"].apply(clean_str),
        "severity":       df["Test Results"].apply(
            lambda x: map_severity(clean_str(x))
        )
    })
    print(f"  Built diagnoses table: {len(diagnoses)} diagnosis records.")

    # ── medications ───────────────────────────────────────────────────────────
    medications = pd.DataFrame({
        "patient_id":      df["patient_id"],
        "drug_name":       df["Medication"].apply(lambda x: clean_str(x, 100)),
        "dosage":          None,  # not in dataset
        "prescribed_date": pd.to_datetime(df["Date of Admission"], errors="coerce").dt.date,
        "end_date":        pd.to_datetime(df["Discharge Date"], errors="coerce").dt.date,
    })
    medications = medications.dropna(subset=["drug_name"])
    print(f"  Built medications table: {len(medications)} medication records.")

    return patients, visits, diagnoses, medications


def map_severity(test_result):
    """Map Kaggle 'Test Results' column to severity enum."""
    if not test_result:
        return None
    r = test_result.lower()
    if "abnormal" in r:
        return "severe"
    if "inconclusive" in r:
        return "moderate"
    if "normal" in r:
        return "mild"
    return "mild"


# ── Insert helpers ────────────────────────────────────────────────────────────
def insert_patients(cur, df):
    rows = [
        (
            int(r.patient_id),
            clean_str(r.name, 100),
            clean_int(r.age),
            clean_str(r.gender, 10),
            clean_str(r.blood_type, 5),
            r.dob
        )
        for r in df.itertuples()
    ]
    execute_values(cur,
        """INSERT INTO patients (patient_id, name, age, gender, blood_type, dob)
           VALUES %s ON CONFLICT DO NOTHING""",
        rows
    )
    print(f"  Inserted {len(rows)} patients.")


def insert_visits(cur, df):
    rows = [
        (
            int(r.visit_id),
            int(r.patient_id),
            r.visit_date,
            clean_str(r.doctor, 100),
            clean_str(r.department, 100),
            r.notes
        )
        for r in df.itertuples()
    ]
    execute_values(cur,
        """INSERT INTO visits (visit_id, patient_id, visit_date, doctor, department, notes)
           VALUES %s ON CONFLICT DO NOTHING""",
        rows
    )
    print(f"  Inserted {len(rows)} visits.")


def insert_diagnoses(cur, df):
    rows = [
        (
            int(r.visit_id),
            r.icd_code,
            clean_str(r.condition_name, 200),
            r.severity
        )
        for r in df.itertuples()
        if r.condition_name
    ]
    execute_values(cur,
        """INSERT INTO diagnoses (visit_id, icd_code, condition_name, severity)
           VALUES %s""",
        rows
    )
    print(f"  Inserted {len(rows)} diagnoses.")


def insert_medications(cur, df):
    rows = [
        (
            int(r.patient_id),
            clean_str(r.drug_name, 100),
            r.dosage,
            r.prescribed_date,
            r.end_date
        )
        for r in df.itertuples()
        if r.drug_name and pd.notna(r.patient_id)
    ]
    execute_values(cur,
        """INSERT INTO medications (patient_id, drug_name, dosage, prescribed_date, end_date)
           VALUES %s""",
        rows
    )
    print(f"  Inserted {len(rows)} medications.")


# ── Sequence reset (so SERIAL picks up after manual IDs) ─────────────────────
def reset_sequences(cur):
    cur.execute("SELECT setval('patients_patient_id_seq', (SELECT MAX(patient_id) FROM patients))")
    cur.execute("SELECT setval('visits_visit_id_seq',     (SELECT MAX(visit_id)   FROM visits))")


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    args = parse_args()

    print("\n=== MediQuery AI — Data Loader ===\n")

    # Load CSV
    print(f"Reading CSV: {args.csv}")
    try:
        df = pd.read_csv(args.csv)
    except FileNotFoundError:
        print(f"ERROR: File not found: {args.csv}")
        sys.exit(1)

    # Build dataframes
    print("\nPreparing tables...")
    patients, visits, diagnoses, medications = build_dataframes(df)

    # Connect
    conn = get_connection(args)
    cur = conn.cursor()

    # Optional truncate
    if args.truncate:
        print("\nTruncating existing data...")
        cur.execute("""
            TRUNCATE risk_flags, medications, diagnoses, visits, patients
            RESTART IDENTITY CASCADE
        """)
        print("  Tables truncated.")

    # Insert
    print("\nInserting data...")
    insert_patients(cur, patients)
    insert_visits(cur, visits)
    insert_diagnoses(cur, diagnoses)
    insert_medications(cur, medications)
    reset_sequences(cur)

    conn.commit()
    cur.close()
    conn.close()

    print("\n✓ Data load complete.\n")
    print("Next step: run scripts/seed_risk_flags.py to populate the custom risk_flags table.")


if __name__ == "__main__":
    main()