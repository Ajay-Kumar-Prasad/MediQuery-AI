"""
config/db_config.py
-------------------
AlloyDB connection configuration for MediQuery AI.
Set values via environment variables or edit directly for local testing.
"""

import os

# ── AlloyDB / PostgreSQL connection ──────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("ALLOYDB_HOST",     "34.135.174.154"),   # AlloyDB primary IP
    "port":     int(os.getenv("ALLOYDB_PORT", "5432")),
    "dbname":   os.getenv("ALLOYDB_DB",       "mediquery"),
    "user":     os.getenv("ALLOYDB_USER",     "postgres"),
    "password": os.getenv("ALLOYDB_PASSWORD", "alloyDB25"),
}

# ── AlloyDB AI / Vertex AI ────────────────────────────────────────────────────
VERTEX_MODEL_ID = os.getenv("VERTEX_MODEL_ID", "text-bison")   # registered model ID

# ── Application settings ──────────────────────────────────────────────────────
MAX_RESULT_ROWS  = 50    # cap results returned to the user
SQL_TIMEOUT_SECS = 30    # query execution timeout

# ── Schema context sent to the model ─────────────────────────────────────────
# This is the natural-language description of your schema that is injected
# into every prompt so the model knows the table and column names.
SCHEMA_CONTEXT = """
Database: hospital patient records system.

Tables:
- patients(patient_id PK, name, age, gender, blood_type, dob)
- visits(visit_id PK, patient_id FK→patients, visit_date, doctor, department, notes)
- diagnoses(diagnosis_id PK, visit_id FK→visits, icd_code, condition_name, severity)
  NOTE: diagnoses links to patients ONLY via visits. No direct patient_id column.
  To get diagnoses for a patient: JOIN diagnoses d ON d.visit_id = v.visit_id JOIN visits v ON v.patient_id = p.patient_id
  severity values: 'mild', 'moderate', 'severe'
- medications(med_id PK, patient_id FK→patients, drug_name, dosage, prescribed_date, end_date)
  end_date is NULL for ongoing prescriptions
- risk_flags(flag_id PK, patient_id FK→patients, flag_type, description, flagged_on)
  flag_type values: 'overdue_checkup', 'polypharmacy', 'chronic', 'high_risk'

Join rules:
- patients → visits: JOIN visits v ON v.patient_id = p.patient_id
- visits → diagnoses: JOIN diagnoses d ON d.visit_id = v.visit_id
- patients → medications: JOIN medications m ON m.patient_id = p.patient_id
- patients → risk_flags: JOIN risk_flags rf ON rf.patient_id = p.patient_id

Rules:
- Always use ILIKE for string comparisons on condition_name and department.
- Use CURRENT_DATE for today's date.
- For active medications: WHERE end_date IS NULL OR end_date > CURRENT_DATE.
- For last visit queries: use MAX(visit_date).
- Return only a single valid PostgreSQL SELECT statement with no explanation.
"""