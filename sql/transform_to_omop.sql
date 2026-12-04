-- OMOP Clinical Data Quality Gate Keeper: Transform synthetic EHR CSVs into OMOP-aligned tables (DuckDB)

CREATE OR REPLACE TABLE omop_person AS
SELECT
    ROW_NUMBER() OVER (ORDER BY patient_id) AS person_id,
    patient_id AS source_patient_id,
    source_system,
    birth_year AS year_of_birth,
    CASE
        WHEN UPPER(TRIM(sex)) = 'M' THEN 8507   -- OMOP standard concept: Male
        WHEN UPPER(TRIM(sex)) = 'F' THEN 8532   -- OMOP standard concept: Female
        ELSE 0                                  -- No matching concept
    END AS gender_concept_id,
    sex AS gender_source_value
FROM read_csv_auto('data/patients.csv', header = true);

CREATE OR REPLACE TABLE omop_visit_occurrence AS
SELECT
    ROW_NUMBER() OVER (ORDER BY e.encounter_id) AS visit_occurrence_id,
    p.person_id,
    e.encounter_id AS source_encounter_id,
    CAST(e.start_date AS DATE) AS visit_start_date,
    CAST(e.end_date AS DATE) AS visit_end_date,
    CASE
        WHEN LOWER(TRIM(e.visit_type)) = 'inpatient' THEN 9201   -- Inpatient Visit
        WHEN LOWER(TRIM(e.visit_type)) = 'outpatient' THEN 9202  -- Outpatient Visit
        WHEN LOWER(TRIM(e.visit_type)) = 'emergency' THEN 9203   -- Emergency Room Visit
        ELSE 0
    END AS visit_concept_id,
    e.visit_type AS visit_source_value
FROM read_csv_auto('data/encounters.csv', header = true) e
LEFT JOIN omop_person p
    ON e.patient_id = p.source_patient_id;

CREATE OR REPLACE TABLE omop_condition_occurrence AS
SELECT
    ROW_NUMBER() OVER (ORDER BY c.condition_id) AS condition_occurrence_id,
    p.person_id,
    v.visit_occurrence_id,
    COALESCE(m.omop_concept_id, 0) AS condition_concept_id,
    m.omop_concept_name,
    CAST(c.condition_date AS DATE) AS condition_start_date,
    c.source_vocab || ':' || c.source_code AS condition_source_value,
    CASE
        WHEN m.omop_concept_id IS NULL THEN 'UNMAPPED'
        ELSE 'MAPPED'
    END AS mapping_status
FROM read_csv_auto('data/conditions.csv', header = true) c
LEFT JOIN omop_person p
    ON c.patient_id = p.source_patient_id
LEFT JOIN omop_visit_occurrence v
    ON c.encounter_id = v.source_encounter_id
LEFT JOIN read_csv_auto('data/concept_map.csv', header = true) m
    ON c.source_vocab = m.source_vocab
   AND c.source_code = m.source_code;

CREATE OR REPLACE TABLE omop_measurement AS
SELECT
    ROW_NUMBER() OVER (ORDER BY meas.measurement_id) AS measurement_id,
    p.person_id,
    COALESCE(m.omop_concept_id, 0) AS measurement_concept_id,
    m.omop_concept_name,
    CAST(meas.measurement_date AS DATE) AS measurement_date,
    meas.value_num AS value_as_number,
    meas.unit AS unit_source_value,
    'LOINC:' || meas.loinc_code AS measurement_source_value
FROM read_csv_auto('data/measurements.csv', header = true) meas
LEFT JOIN omop_person p
    ON meas.patient_id = p.source_patient_id
LEFT JOIN read_csv_auto('data/concept_map.csv', header = true) m
    ON m.source_vocab = 'LOINC'
   AND meas.loinc_code = m.source_code;

-- Quick preview of mapped vs. unmapped conditions
SELECT
    condition_occurrence_id,
    person_id,
    condition_concept_id,
    omop_concept_name,
    condition_source_value,
    mapping_status
FROM omop_condition_occurrence
ORDER BY condition_occurrence_id;