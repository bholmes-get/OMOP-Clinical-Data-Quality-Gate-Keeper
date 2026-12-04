"""Generate synthetic multi-provider EHR data with realistic data quality edge cases."""

from pathlib import Path
import pandas as pd


def generate_synthetic_ehr(output_dir: str = "data") -> None:
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # 1. Synthetic patients across two provider feeds
    patients = pd.DataFrame(
        [
            {"patient_id": "P001", "source_system": "EHR_ALPHA", "birth_year": 1978, "sex": "F"},
            {"patient_id": "P002", "source_system": "EHR_ALPHA", "birth_year": 1965, "sex": "M"},
            {"patient_id": "P003", "source_system": "EHR_BETA", "birth_year": 1991, "sex": "F"},
            {"patient_id": "P004", "source_system": "EHR_BETA", "birth_year": 1954, "sex": "M"},
            # Orphan patient with no encounters to test completeness/referential checks
            {"patient_id": "P005", "source_system": "EHR_ALPHA", "birth_year": 1984, "sex": "F"},
        ]
    )

    # 2. Encounters (includes a date order anomaly for P003)
    encounters = pd.DataFrame(
        [
            {
                "encounter_id": "E101",
                "patient_id": "P001",
                "start_date": "2025-01-10",
                "end_date": "2025-01-12",
                "visit_type": "Inpatient",
            },
            {
                "encounter_id": "E102",
                "patient_id": "P002",
                "start_date": "2025-02-03",
                "end_date": "2025-02-03",
                "visit_type": "Outpatient",
            },
            {
                "encounter_id": "E103",
                "patient_id": "P003",
                "start_date": "2025-03-15",
                "end_date": "2025-03-10",  # End before start (DQ flag)
                "visit_type": "Emergency",
            },
            {
                "encounter_id": "E104",
                "patient_id": "P004",
                "start_date": "2025-01-20",
                "end_date": "2025-01-25",
                "visit_type": "Inpatient",
            },
        ]
    )

    # 3. Diagnoses (ICD-10-CM / SNOMED style codes, including an unmapped code)
    conditions = pd.DataFrame(
        [
            {
                "condition_id": "C01",
                "patient_id": "P001",
                "encounter_id": "E101",
                "source_vocab": "ICD10CM",
                "source_code": "E11.9",
                "condition_date": "2025-01-10",
            },
            {
                "condition_id": "C02",
                "patient_id": "P002",
                "encounter_id": "E102",
                "source_vocab": "ICD10CM",
                "source_code": "I10",
                "condition_date": "2025-02-03",
            },
            {
                "condition_id": "C03",
                "patient_id": "P003",
                "encounter_id": "E103",
                "source_vocab": "SNOMED",
                "source_code": "195967001",
                "condition_date": "2025-03-15",
            },
            {
                "condition_id": "C04",
                "patient_id": "P004",
                "encounter_id": "E104",
                "source_vocab": "ICD10CM",
                "source_code": "ZZZ.999",  # Unmapped / invalid code (DQ flag)
                "condition_date": "2025-01-21",
            },
        ]
    )

    # 4. Lab measurements (LOINC codes, including an implausible HbA1c value)
    measurements = pd.DataFrame(
        [
            {
                "measurement_id": "M01",
                "patient_id": "P001",
                "loinc_code": "4548-4",
                "value_num": 7.4,
                "unit": "%",
                "measurement_date": "2025-01-11",
            },
            {
                "measurement_id": "M02",
                "patient_id": "P002",
                "loinc_code": "2339-0",
                "value_num": 112.0,
                "unit": "mg/dL",
                "measurement_date": "2025-02-03",
            },
            {
                "measurement_id": "M03",
                "patient_id": "P004",
                "loinc_code": "4548-4",
                "value_num": 42.0,  # Physiologically implausible HbA1c % (DQ flag)
                "unit": "%",
                "measurement_date": "2025-01-22",
            },
        ]
    )

    # 5. Concept mapping lookup table (source code -> OMOP standard concept)
    concept_map = pd.DataFrame(
        [
            {
                "source_vocab": "ICD10CM",
                "source_code": "E11.9",
                "omop_concept_id": 201826,
                "omop_concept_name": "Type 2 diabetes mellitus without complication",
                "domain_id": "Condition",
            },
            {
                "source_vocab": "ICD10CM",
                "source_code": "I10",
                "omop_concept_id": 320128,
                "omop_concept_name": "Essential hypertension",
                "domain_id": "Condition",
            },
            {
                "source_vocab": "SNOMED",
                "source_code": "195967001",
                "omop_concept_id": 317009,
                "omop_concept_name": "Asthma",
                "domain_id": "Condition",
            },
            {
                "source_vocab": "LOINC",
                "source_code": "4548-4",
                "omop_concept_id": 3004410,
                "omop_concept_name": "Hemoglobin A1c/Hemoglobin.total in Blood",
                "domain_id": "Measurement",
            },
            {
                "source_vocab": "LOINC",
                "source_code": "2339-0",
                "omop_concept_id": 3000907,
                "omop_concept_name": "Glucose [Mass/volume] in Blood",
                "domain_id": "Measurement",
            },
        ]
    )

    patients.to_csv(out_path / "patients.csv", index=False)
    encounters.to_csv(out_path / "encounters.csv", index=False)
    conditions.to_csv(out_path / "conditions.csv", index=False)
    measurements.to_csv(out_path / "measurements.csv", index=False)
    concept_map.to_csv(out_path / "concept_map.csv", index=False)


if __name__ == "__main__":
    generate_synthetic_ehr()
    print("Synthetic EHR files generated in data/")