"""OMOP Clinical Data Quality Gate Keeper: validates synthetic EHR data before OMOP loading."""

from datetime import datetime, timezone
import json
from pathlib import Path
import pandas as pd


def run_dq_checks(data_dir: str = "data") -> dict[str, pd.DataFrame]:
    data_path = Path(data_dir)

    patients = pd.read_csv(data_path / "patients.csv")
    encounters = pd.read_csv(data_path / "encounters.csv")
    conditions = pd.read_csv(data_path / "conditions.csv")
    measurements = pd.read_csv(data_path / "measurements.csv")
    concept_map = pd.read_csv(data_path / "concept_map.csv")

    # Gate 1: Completeness / Referential Check (patients with zero encounters)
    patients_with_encounters = set(encounters["patient_id"].dropna())
    orphan_patients = patients[~patients["patient_id"].isin(patients_with_encounters)].copy()

    # Gate 2: Temporal Consistency (encounter end_date earlier than start_date)
    enc = encounters.copy()
    enc["start_dt"] = pd.to_datetime(enc["start_date"], errors="coerce")
    enc["end_dt"] = pd.to_datetime(enc["end_date"], errors="coerce")
    bad_encounter_dates = enc[enc["end_dt"] < enc["start_dt"]][
        ["encounter_id", "patient_id", "start_date", "end_date", "visit_type"]
    ].copy()

    # Gate 3: Vocabulary Standardization (condition codes missing an OMOP concept mapping)
    mapped_conditions = conditions.merge(
        concept_map,
        on=["source_vocab", "source_code"],
        how="left",
    )
    unmapped_conditions = mapped_conditions[mapped_conditions["omop_concept_id"].isna()][
        ["condition_id", "patient_id", "encounter_id", "source_vocab", "source_code", "condition_date"]
    ].copy()

    # Gate 4: Clinical Plausibility (HbA1c LOINC 4548-4 outside 2.0% - 25.0%)
    implausible_hba1c = measurements[
        (measurements["loinc_code"] == "4548-4")
        & ((measurements["value_num"] < 2.0) | (measurements["value_num"] > 25.0))
    ][["measurement_id", "patient_id", "loinc_code", "value_num", "unit", "measurement_date"]].copy()

    return {
        "orphan_patients": orphan_patients,
        "bad_encounter_dates": bad_encounter_dates,
        "unmapped_conditions": unmapped_conditions,
        "implausible_hba1c": implausible_hba1c,
    }


def export_dq_outputs(results: dict[str, pd.DataFrame], output_dir: str = "outputs") -> Path:
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    check_counts = {name: int(len(df)) for name, df in results.items()}
    total_issues = int(sum(check_counts.values()))
    gate_decision = "APPROVED_FOR_OMOP_LOAD" if total_issues == 0 else "QUARANTINED"

    for check_name, df in results.items():
        df.to_csv(out_path / f"quarantine_{check_name}.csv", index=False)

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "gate_decision": gate_decision,
        "total_issues": total_issues,
        "checks": check_counts,
    }
    summary_file = out_path / "dq_summary.json"
    summary_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary_file


def print_dq_report(results: dict[str, pd.DataFrame]) -> None:
    print("=== OMOP CLINICAL DATA QUALITY GATE KEEPER REPORT ===")
    total_issues = 0
    for check_name, df in results.items():
        issue_count = len(df)
        total_issues += issue_count
        status = "PASS" if df.empty else f"FLAG ({issue_count} issue(s))"
        print(f"\n[{status}] {check_name}")
        if not df.empty:
            print(df.to_string(index=False))

    print("\n" + "=" * 53)
    if total_issues == 0:
        print("GATE DECISION: APPROVED FOR OMOP CDM LOAD")
    else:
        print(f"GATE DECISION: QUARANTINED ({total_issues} total issue(s) require review)")


if __name__ == "__main__":
    dq_results = run_dq_checks()
    print_dq_report(dq_results)
    exported_summary = export_dq_outputs(dq_results)
    print(f"\nExported DQ summary and quarantine files to: {exported_summary.parent}")