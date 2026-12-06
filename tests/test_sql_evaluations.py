import json
from pathlib import Path

from evals.run_sql_evals import evaluate_cases, results_equal
from services.user_data_service import UserDataService


def test_reference_benchmark_checks_fixed_expected_results(tmp_path):
    root = Path(__file__).resolve().parents[1]
    cases = json.loads((root / "evals/sql/cases.json").read_text(encoding="utf-8"))["cases"]
    data = UserDataService(root / "data/external/users.json", root / "data/external/records.csv", tmp_path / "data.sqlite3")
    summary = evaluate_cases(cases, data, mode="reference", output_dir=tmp_path / "results")
    assert summary["evaluation_scope"] == "reference_plan_pipeline_only"
    assert summary["passed"] == summary["turns"] == 26
    assert summary["trace_complete"] == 26


def test_result_comparison_handles_numbers_nulls_and_order():
    assert results_equal([[85.5, None]], [[85.50000001, None]])
    assert not results_equal([[None]], [[0]])
    assert not results_equal([[1], [2]], [[2], [1]])
    assert results_equal([[1], [2]], [[2], [1]], ordered=False)
