# Architecture, OMOP Mapping & Data Governance

## Purpose
The **OMOP Clinical Data Quality Gate Keeper** validates multi-provider Electronic Health Record (EHR) extracts prior to loading standardized analytical tables aligned with the Observational Medical Outcomes Partnership Common Data Model (OMOP CDM).

## Pipeline Flow
1. **Source Extraction (`data/`)**: Multi-source synthetic EHR extracts (`patients.csv`, `encounters.csv`, `conditions.csv`, `measurements.csv`) alongside a vocabulary lookup table (`concept_map.csv`).
2. **Pre-Load Gatekeeping (`src/dq_gatekeeper.py`)**: Evaluates incoming records against deterministic completeness, temporal, vocabulary, and clinical plausibility rules and flags anomalies before downstream use.
3. **OMOP Standardization (`sql/transform_to_omop.sql`)**: Uses DuckDB to transform raw extracts into OMOP-aligned tables (`omop_person`, `omop_visit_occurrence`, `omop_condition_occurrence`, `omop_measurement`), assigning standard concept IDs where mapped and `0` (`UNMAPPED`) when unmapped.
4. **Automated Verification (`tests/test_dq_and_omop.py`)**: Runs `pytest` checks to confirm gatekeeper detection and OMOP mapping counts remain consistent across changes.

## Data Quality Gate Rules
- **Orphan Patients (`orphan_patients`)**: Flags patient records with no corresponding encounter records to catch incomplete extracts or broken joins.
- **Encounter Date Order (`bad_encounter_dates`)**: Flags encounters where `end_date` precedes `start_date`.
- **Unmapped Condition Codes (`unmapped_conditions`)**: Flags source diagnosis codes (`ICD10CM`, `SNOMED`, etc.) lacking a matching standard OMOP concept ID in `concept_map.csv`.
- **Clinical Plausibility (`implausible_hba1c`)**: Flags HbA1c (`LOINC:4548-4`) values outside `2.0%`–`25.0%` as potential unit, entry, or assay anomalies requiring clinical/data review.

## Vocabulary & OMOP Alignment Conventions
- Source vocabularies (`ICD10CM`, `SNOMED`, `LOINC`) are joined to standard OMOP concepts via `concept_map.csv`, preserving source values (`*_source_value`) alongside standard concept IDs (`*_concept_id`) for traceability.
- Unmapped source codes are explicitly surfaced (`mapping_status = 'UNMAPPED'`, concept ID `0`) rather than silently dropped.

## AI Usage, Reproducibility & Privacy Governance
- **Synthetic Data Only**: All datasets in this repository are synthetic; no Protected Health Information (PHI) or Personally Identifiable Information (PII) is used or stored.
- **Verification & Reproducibility**: Code, SQL queries, and mapping logic generated or assisted by AI tools are inspected line by line, executed deterministically in a local `.venv` environment, and verified with `pytest`.
- **Privacy Protection**: Prompts and workflows avoid exposing sensitive patient or proprietary system data; outputs are audited before sharing or downstream analytical use.