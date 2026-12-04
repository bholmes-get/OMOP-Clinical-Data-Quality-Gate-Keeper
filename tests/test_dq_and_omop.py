"""Automated tests for OMOP Clinical Data Quality Gate Keeper and DuckDB SQL transform."""

from pathlib import Path
import duckdb
import pytest

from src.dq_gatekeeper import export_dq_outputs, run_dq_checks


def test_dq_gatekeeper_catches_expected_issues() -> None:
    results = run_dq_checks("data")

    assert len(results["orphan_patients"]) == 1
    assert results["orphan_patients"]["patient_id"].iloc[0] == "P005"

    assert len(results["bad_encounter_dates"]) == 1
    assert results["bad_encounter_dates"]["encounter_id"].iloc[0] == "E103"

    assert len(results["unmapped_conditions"]) == 1
    assert results["unmapped_conditions"]["source_code"].iloc[0] == "ZZZ.999"

    assert len(results["implausible_hba1c"]) == 1
    assert results["implausible_hba1c"]["measurement_id"].iloc[0] == "M03"


def test_omop_condition_mapping_counts() -> None:
    sql_path = Path("sql/transform_to_omop.sql")
    assert sql_path.exists()

    con = duckdb.connect()
    con.execute(sql_path.read_text(encoding="utf-8"))

    counts = dict(
        con.execute(
            "SELECT mapping_status, COUNT(*) FROM omop_condition_occurrence GROUP BY mapping_status"
        ).fetchall()
    )

    assert counts.get("MAPPED") == 3
    assert counts.get("UNMAPPED") == 1

def test_export_dq_outputs(tmp_path: Path) -> None:
    results = run_dq_checks("data")
    summary_file = export_dq_outputs(results, output_dir=str(tmp_path))

    assert summary_file.exists()
    assert (tmp_path / "quarantine_orphan_patients.csv").exists()
    assert (tmp_path / "quarantine_bad_encounter_dates.csv").exists()
    assert (tmp_path / "quarantine_unmapped_conditions.csv").exists()
    assert (tmp_path / "quarantine_implausible_hba1c.csv").exists()