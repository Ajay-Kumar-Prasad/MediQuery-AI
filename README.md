# MediQuery AI 🏥
### Hospital Patient Records & Natural Language Query System

> **GenAI Academy APAC Edition · Track 3 · AlloyDB AI Project**

![Healthcare](https://img.shields.io/badge/Domain-Healthcare-0F6E56?style=flat-square)
![AlloyDB](https://img.shields.io/badge/Database-AlloyDB%20AI-1D9E75?style=flat-square)
![PostgreSQL](https://img.shields.io/badge/Engine-PostgreSQL-185FA5?style=flat-square)
![Python](https://img.shields.io/badge/Language-Python%203.9+-534AB7?style=flat-square)
![GCP](https://img.shields.io/badge/Cloud-Google%20Cloud-639922?style=flat-square)

**Live Demo:**[https://mediquery-ai-318808090470.us-central1.run.app/](https://mediquery-ai-318808090470.us-central1.run.app/)

---

## Use Case

> **"Querying patient medical records and symptoms using natural language to support clinical decision-making."**

Healthcare workers — doctors, nurses, and administrative staff — often need to quickly locate patient records based on complex criteria: age, diagnosis, medication history, last visit date, or risk status. Writing raw SQL for these lookups is impractical in a clinical environment.

**MediQuery AI** solves this by converting plain English questions into SQL, executing them against AlloyDB, and returning structured results immediately — no SQL knowledge required.

---

## What It Builds

| Requirement | Implementation |
|---|---|
| Custom dataset (not lab default) | Kaggle Healthcare Dataset — 10,000 synthetic patient records |
| Schema created/modified by you | `risk_flags` table — fully custom, not in any downloaded dataset |
| AlloyDB AI natural language enabled | `google_ml_integration` extension + Vertex AI `gemini-2.5-flash` |
| Original natural language queries | 5 original queries written for this use case |
| NL → SQL → Execute → Results | Full pipeline: `google_ml.predict()` → execute → structured output |

---

## Screenshots

![alt text](assets/image1.png) ![alt text](assets/image2.png) ![alt text](assets/image3.png) ![alt text](assets/image4.png)

## System Architecture

```
User (natural language input)
        │
        ▼
┌───────────────────┐
│   app.py (CLI)    │  Python — accepts NL query from user
└────────┬──────────┘
         │
         ▼
┌───────────────────────────────┐
│   AlloyDB AI                  │
│   google_ml.predict()         │  Calls Vertex AI text-bison
│   NL → SQL translation        │  Returns executable SQL
└────────┬──────────────────────┘
         │
         ▼
┌───────────────────────────────┐
│   AlloyDB for PostgreSQL      │  Executes SQL query
│   5-table patient schema      │  Returns structured results
└───────────────────────────────┘
         │
         ▼
  Structured results → User
```

---

## Database Schema

### `patients`
Core demographic information for each patient.

| Column | Type | Description |
|---|---|---|
| `patient_id` | SERIAL PK | Auto-generated unique identifier |
| `name` | VARCHAR(100) | Full name of patient |
| `age` | INT | Age in years |
| `gender` | VARCHAR(10) | Gender of patient |
| `blood_type` | VARCHAR(5) | ABO blood type (e.g. A+, O-) |
| `dob` | DATE | Date of birth |

### `visits`
Every hospital visit or admission per patient.

| Column | Type | Description |
|---|---|---|
| `visit_id` | SERIAL PK | Auto-generated unique identifier |
| `patient_id` | INT FK | References `patients.patient_id` |
| `visit_date` | DATE | Date of hospital visit or admission |
| `doctor` | VARCHAR(100) | Name of attending physician |
| `department` | VARCHAR(100) | Hospital department (e.g. Cardiology) |
| `notes` | TEXT | Free-text clinical notes from visit |

### `diagnoses`
Medical conditions diagnosed during each visit.

| Column | Type | Description |
|---|---|---|
| `diagnosis_id` | SERIAL PK | Auto-generated unique identifier |
| `visit_id` | INT FK | References `visits.visit_id` |
| `icd_code` | VARCHAR(10) | ICD-10 diagnosis code |
| `condition_name` | VARCHAR(200) | Human-readable condition name |
| `severity` | VARCHAR(20) | One of: `mild`, `moderate`, `severe` |

### `medications`
All prescriptions issued to patients over time.

| Column | Type | Description |
|---|---|---|
| `med_id` | SERIAL PK | Auto-generated unique identifier |
| `patient_id` | INT FK | References `patients.patient_id` |
| `drug_name` | VARCHAR(100) | Name of the prescribed drug |
| `dosage` | VARCHAR(50) | Dosage and frequency (e.g. 500mg twice daily) |
| `prescribed_date` | DATE | Date prescription was written |
| `end_date` | DATE | Date prescription ends (`NULL` = ongoing) |

### `risk_flags` ⭐ Custom Table
**Created for this project.** Stores clinical risk flags assigned to patients for proactive care management. This table does not exist in any downloaded dataset — it was designed and added as part of this project.

| Column | Type | Description |
|---|---|---|
| `flag_id` | SERIAL PK | Auto-generated unique identifier |
| `patient_id` | INT FK | References `patients.patient_id` |
| `flag_type` | VARCHAR(50) | Category: `overdue_checkup`, `polypharmacy`, `chronic` |
| `description` | TEXT | Human-readable explanation of the flag |
| `flagged_on` | DATE | Date flag was created (default: `CURRENT_DATE`) |

---

## Dataset

**Source:** [Kaggle — Healthcare Dataset by prasad22](https://www.kaggle.com/datasets/prasad22/healthcare-dataset)

| Property | Details |
|---|---|
| Rows | ~10,000 synthetic patient records |
| Format | Single CSV, no PII, clean data |
| Licence | Creative Commons — free for educational use |
| Columns | Name, Age, Gender, Blood Type, Medical Condition, Doctor, Hospital, Admission Date, Billing Amount, Test Results |
| Why chosen | Synthetic (no privacy concerns), rich enough for multi-table joins, maps cleanly to the 5-table schema |

---

## Setup & Installation

### Prerequisites

- Google Cloud account with billing enabled
- `gcloud` CLI installed and authenticated
- Python 3.9+
- `psql` (PostgreSQL client)

### Step 1 — Provision AlloyDB

```bash
gcloud alloydb clusters create mediquery-cluster \
  --region=us-central1 \
  --password=YourSecurePassword123

gcloud alloydb instances create mediquery-primary \
  --cluster=mediquery-cluster \
  --region=us-central1 \
  --instance-type=PRIMARY \
  --cpu-count=2
```

> Provisioning takes approximately 10–15 minutes.

### Step 2 — Create the Schema

```bash
psql -h <ALLOYDB_IP> -U postgres -d postgres -f schema.sql
```

### Step 3 — Install Python Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Load the Dataset

Download the CSV from Kaggle, then run:

```bash
python scripts/load_data.py \
  --csv healthcare_dataset.csv \
  --host <ALLOYDB_IP> \
  --password YourSecurePassword123
```

### Step 5 — Enable AlloyDB AI

Connect to the database via `psql` and run:

```sql
-- Enable the AI extension
CREATE EXTENSION IF NOT EXISTS google_ml_integration CASCADE;

-- Register Vertex AI model
CALL google_ml.create_model(
  model_id             => 'text-bison',
  model_provider       => 'google',
  model_type           => 'text_generation',
  model_qualified_name => 'text-bison@002'
);
```

> Also grant the AlloyDB service account the **Vertex AI User** IAM role in the GCP console.

### Step 6 — Run the Application

```bash
python app.py
```

You will see:

```
MediQuery AI — Hospital Patient Records
Enter your query: _
```

---

## Sample Natural Language Queries

### Query 1 — Patient risk identification
**Input:**
```
Show me diabetic patients over 60 who haven't visited in the last 6 months
```
**Generated SQL:**
```sql
SELECT p.name, p.age, MAX(v.visit_date) AS last_visit
FROM patients p
JOIN visits v ON v.patient_id = p.patient_id
JOIN diagnoses d ON d.visit_id IN (
    SELECT visit_id FROM visits WHERE patient_id = p.patient_id
)
WHERE d.condition_name ILIKE '%diabetes%'
  AND p.age > 60
GROUP BY p.patient_id, p.name, p.age
HAVING MAX(v.visit_date) < NOW() - INTERVAL '6 months';
```

---

### Query 2 — Polypharmacy alert
**Input:**
```
Which patients are currently on more than 3 active medications?
```
**Generated SQL:**
```sql
SELECT p.name, p.age, COUNT(m.med_id) AS active_meds
FROM patients p
JOIN medications m ON m.patient_id = p.patient_id
WHERE m.end_date IS NULL OR m.end_date > CURRENT_DATE
GROUP BY p.patient_id, p.name, p.age
HAVING COUNT(m.med_id) > 3
ORDER BY active_meds DESC;
```

---

### Query 3 — Trend analysis
**Input:**
```
What are the top 5 most common conditions among patients aged 40 to 60?
```
**Generated SQL:**
```sql
SELECT d.condition_name, COUNT(*) AS occurrences
FROM diagnoses d
JOIN visits v ON v.visit_id = d.visit_id
JOIN patients p ON p.patient_id = v.patient_id
WHERE p.age BETWEEN 40 AND 60
GROUP BY d.condition_name
ORDER BY occurrences DESC
LIMIT 5;
```

---

### Query 4 — Department filter
**Input:**
```
List all severe cases admitted to cardiology in 2024
```
**Generated SQL:**
```sql
SELECT p.name, v.visit_date, v.doctor, d.condition_name
FROM patients p
JOIN visits v ON v.patient_id = p.patient_id
JOIN diagnoses d ON d.visit_id = v.visit_id
WHERE v.department ILIKE '%cardiology%'
  AND d.severity = 'severe'
  AND EXTRACT(YEAR FROM v.visit_date) = 2024
ORDER BY v.visit_date DESC;
```

---

### Query 5 — Custom risk_flags table
**Input:**
```
Show patients flagged as overdue for a checkup who also have a chronic condition
```
**Generated SQL:**
```sql
SELECT p.name, p.age, rf.description AS flag_reason, d.condition_name
FROM patients p
JOIN risk_flags rf ON rf.patient_id = p.patient_id
JOIN visits v ON v.patient_id = p.patient_id
JOIN diagnoses d ON d.visit_id = v.visit_id
WHERE rf.flag_type = 'overdue_checkup'
  AND d.condition_name ILIKE '%chronic%'
ORDER BY p.age DESC;
```

---

## Repository Structure

```
mediquery-ai/
├── app.py                    # Main application entry point (CLI)
├── requirements.txt          # Python dependencies
├── schema.sql                # Database schema — all 5 tables
├── README.md                 # This file
├── scripts/
│   ├── load_data.py          # Splits Kaggle CSV → loads into AlloyDB
│   └── seed_risk_flags.py    # Populates the custom risk_flags table
├── queries/
│   └── sample_queries.sql    # All 5 demonstration queries
└── config/
    └── db_config.py          # AlloyDB connection settings
```

---

## Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Database | AlloyDB for PostgreSQL | Stores all patient data |
| AI Extension | `google_ml_integration` | Connects AlloyDB to Vertex AI |
| NL Model | Vertex AI `text-bison@002` | Converts NL queries to SQL |
| App Runtime | Python 3.9+ | Data loader, CLI, query executor |
| Cloud Platform | Google Cloud Platform | Hosts AlloyDB and Vertex AI |
| Data Source | Kaggle Healthcare Dataset | 10K synthetic patient records |

---

## Acknowledgements

- **Dataset:** [Kaggle Healthcare Dataset](https://www.kaggle.com/datasets/prasad22/healthcare-dataset) by prasad22 (CC0 licence)
- **Platform:** Google Cloud AlloyDB and Vertex AI
- **Programme:** GenAI Academy APAC Edition, Track 3

---

## Licence

This project was submitted as part of the GenAI Academy APAC programme and is intended for educational demonstration purposes only. The dataset used is fully synthetic and contains no real patient data.
