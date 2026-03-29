-- ============================================================
-- MediQuery AI — Sample Natural Language Queries
-- All queries are original, written for this project.
-- ============================================================


-- ── Query 1: Patient Risk Identification ─────────────────────────────────────
-- NL: "Show me diabetic patients over 60 who haven't visited in the last 6 months"
-- Demonstrates: multi-table join, date arithmetic, HAVING clause

SELECT
    p.patient_id,
    p.name,
    p.age,
    MAX(v.visit_date)     AS last_visit,
    d.condition_name
FROM patients p
JOIN visits v
    ON v.patient_id = p.patient_id
JOIN diagnoses d
    ON d.visit_id IN (
        SELECT visit_id FROM visits WHERE patient_id = p.patient_id
    )
WHERE
    d.condition_name ILIKE '%diabetes%'
    AND p.age > 60
GROUP BY
    p.patient_id, p.name, p.age, d.condition_name
HAVING
    MAX(v.visit_date) < CURRENT_DATE - INTERVAL '6 months'
ORDER BY
    last_visit ASC;


-- ── Query 2: Polypharmacy Alert ───────────────────────────────────────────────
-- NL: "Which patients are currently on more than 3 active medications?"
-- Demonstrates: aggregation, HAVING, active medication filter

SELECT
    p.patient_id,
    p.name,
    p.age,
    COUNT(m.med_id)       AS active_medication_count,
    STRING_AGG(m.drug_name, ', ' ORDER BY m.drug_name) AS medications
FROM patients p
JOIN medications m
    ON m.patient_id = p.patient_id
WHERE
    m.end_date IS NULL OR m.end_date > CURRENT_DATE
GROUP BY
    p.patient_id, p.name, p.age
HAVING
    COUNT(m.med_id) > 3
ORDER BY
    active_medication_count DESC;


-- ── Query 3: Condition Trend Analysis ────────────────────────────────────────
-- NL: "What are the top 5 most common conditions among patients aged 40 to 60?"
-- Demonstrates: GROUP BY, COUNT, ORDER BY, LIMIT, age range filter

SELECT
    d.condition_name,
    COUNT(*)              AS occurrences,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2
    )                     AS percentage
FROM diagnoses d
JOIN visits v
    ON v.visit_id = d.visit_id
JOIN patients p
    ON p.patient_id = v.patient_id
WHERE
    p.age BETWEEN 40 AND 60
GROUP BY
    d.condition_name
ORDER BY
    occurrences DESC
LIMIT 5;


-- ── Query 4: Department & Severity Filter ────────────────────────────────────
-- NL: "List all severe cases admitted to cardiology in 2024"
-- Demonstrates: department filter, severity filter, year extraction

SELECT
    p.patient_id,
    p.name,
    p.age,
    v.visit_date,
    v.doctor,
    v.department,
    d.condition_name,
    d.severity
FROM patients p
JOIN visits v
    ON v.patient_id = p.patient_id
JOIN diagnoses d
    ON d.visit_id = v.visit_id
WHERE
    v.department ILIKE '%cardiology%'
    AND d.severity = 'severe'
    AND EXTRACT(YEAR FROM v.visit_date) = 2024
ORDER BY
    v.visit_date DESC;


-- ── Query 5: Custom risk_flags Table ─────────────────────────────────────────
-- NL: "Show patients flagged as overdue for a checkup who also have a chronic condition"
-- Demonstrates: joins with the custom risk_flags table, double-condition filter

SELECT
    p.patient_id,
    p.name,
    p.age,
    p.gender,
    rf.flag_type,
    rf.description        AS flag_reason,
    rf.flagged_on,
    d.condition_name      AS chronic_condition
FROM patients p
JOIN risk_flags rf
    ON rf.patient_id = p.patient_id
JOIN visits v
    ON v.patient_id = p.patient_id
JOIN diagnoses d
    ON d.visit_id = v.visit_id
WHERE
    rf.flag_type = 'overdue_checkup'
    AND d.condition_name ILIKE ANY(ARRAY[
        '%diabetes%', '%hypertension%', '%asthma%',
        '%arthritis%', '%chronic%', '%cancer%', '%obesity%'
    ])
ORDER BY
    p.age DESC;