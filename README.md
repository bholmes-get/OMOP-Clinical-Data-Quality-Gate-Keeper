# OMOP-Clinical-Data-Quality-Gate-Keeper

## Overview
Pipeline prototype focused on ingesting multi-source EHR data, standardizing clinical vocabularies (ICD, CPT, LOINC, SNOMED-CT) into OMOP Common Data Model (CDM) structures, enforcing automated data quality (DQ) gates, and supporting Real-World Evidence (RWE) readiness.

## Repository Structure
- `data/` — Synthetic EHR source files and concept/vocabulary mapping tables.
- `docs/` — Architecture notes, mapping rules, and clinical/technical summaries.
- `sql/` — OMOP CDM table schemas and transformation SQL.
- `src/` — Python ingestion, vocabulary standardization, DQ gatekeeping, and analysis scripts.
- `tests/` — Automated tests validating transformations and data quality gates.

## AI & Data Governance Notes
- Uses synthetic data only; no real PHI/PII is included or processed.
- AI-assisted code or mapping suggestions are reviewed, tested, and verified for accuracy, reproducibility, and privacy before use.
