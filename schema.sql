-- ============================================================
-- MediQuery AI — Database Schema
-- AlloyDB for PostgreSQL
-- GenAI Academy APAC · Track 3
-- ============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS google_ml_integration CASCADE;

-- ============================================================
-- TABLE 1: patients
-- Core demographic information for each patient
-- ============================================================
CREATE TABLE IF NOT EXISTS patients (
    patient_id  SERIAL PRIMARY KEY,
    name        VARCHAR(100)  NOT NULL,
    age         INT           CHECK (age >= 0 AND age <= 150),
    gender      VARCHAR(10),
    blood_type  VARCHAR(5),
    dob         DATE
);

-- ============================================================
-- TABLE 2: visits
-- Every hospital visit or admission per patient
-- ============================================================
CREATE TABLE IF NOT EXISTS visits (
    visit_id    SERIAL PRIMARY KEY,
    patient_id  INT           NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    visit_date  DATE          NOT NULL,
    doctor      VARCHAR(100),
    department  VARCHAR(100),
    notes       TEXT
);

-- ============================================================
-- TABLE 3: diagnoses
-- Medical conditions diagnosed during each visit
-- ============================================================
CREATE TABLE IF NOT EXISTS diagnoses (
    diagnosis_id    SERIAL PRIMARY KEY,
    visit_id        INT           NOT NULL REFERENCES visits(visit_id) ON DELETE CASCADE,
    icd_code        VARCHAR(10),
    condition_name  VARCHAR(200)  NOT NULL,
    severity        VARCHAR(20)   CHECK (severity IN ('mild', 'moderate', 'severe'))
);

-- ============================================================
-- TABLE 4: medications
-- All prescriptions issued to patients over time
-- ============================================================
CREATE TABLE IF NOT EXISTS medications (
    med_id          SERIAL PRIMARY KEY,
    patient_id      INT           NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    drug_name       VARCHAR(100)  NOT NULL,
    dosage          VARCHAR(50),
    prescribed_date DATE,
    end_date        DATE          -- NULL means ongoing prescription
);

-- ============================================================
-- TABLE 5: risk_flags  (CUSTOM TABLE — created for this project)
-- Stores clinical risk flags for proactive patient care management.
-- This table is not derived from any downloaded dataset.
-- ============================================================
CREATE TABLE IF NOT EXISTS risk_flags (
    flag_id     SERIAL PRIMARY KEY,
    patient_id  INT           NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    flag_type   VARCHAR(50)   NOT NULL CHECK (flag_type IN ('overdue_checkup', 'polypharmacy', 'chronic', 'high_risk')),
    description TEXT,
    flagged_on  DATE          NOT NULL DEFAULT CURRENT_DATE
);

-- ============================================================
-- INDEXES for performance
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_visits_patient_id      ON visits(patient_id);
CREATE INDEX IF NOT EXISTS idx_visits_visit_date       ON visits(visit_date);
CREATE INDEX IF NOT EXISTS idx_diagnoses_visit_id      ON diagnoses(visit_id);
CREATE INDEX IF NOT EXISTS idx_diagnoses_condition     ON diagnoses(condition_name);
CREATE INDEX IF NOT EXISTS idx_medications_patient_id  ON medications(patient_id);
CREATE INDEX IF NOT EXISTS idx_medications_end_date    ON medications(end_date);
CREATE INDEX IF NOT EXISTS idx_risk_flags_patient_id   ON risk_flags(patient_id);
CREATE INDEX IF NOT EXISTS idx_risk_flags_type         ON risk_flags(flag_type);
CREATE INDEX IF NOT EXISTS idx_patients_age            ON patients(age);

-- ============================================================
-- VERIFY
-- ============================================================
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;