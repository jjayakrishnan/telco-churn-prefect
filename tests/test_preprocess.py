"""Unit tests for ingestion and preprocessing (Naveen).

Run: pytest tests -q
"""
import sys
from pathlib import Path

import pandas as pd
import pytest
from prefect.logging import disable_run_logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import telco_flow as tf  # noqa: E402


def make_raw() -> pd.DataFrame:
    """Six customers. Row 1 has a blank TotalCharges, like the real file."""
    return pd.DataFrame(
        {
            "customerID": list("abcdef"),
            "SeniorCitizen": [0, 1, 0, 0, 1, 0],
            "tenure": [1, 10, 20, 30, 40, 72],
            "MonthlyCharges": [20.0, 40.0, 60.0, 80.0, 100.0, 118.0],
            "TotalCharges": ["20.0", " ", "1200", "2400", "4000", "8500"],
            "Churn": ["No", "Yes", "No", "No", "Yes", "No"],
        }
    )


def run_preprocess(raw: pd.DataFrame) -> dict:
    with disable_run_logger():
        return tf.preprocess_data.fn(raw)


def test_blank_total_charges_are_imputed():
    result = run_preprocess(make_raw())

    assert result["clean"].isna().sum().sum() == 0


def test_missing_report_before_imputation():
    result = run_preprocess(make_raw())

    assert result["missing_before"] == {"TotalCharges": 1}


def test_imputed_value_is_the_median():
    raw = make_raw()
    expected_median = pd.to_numeric(raw["TotalCharges"], errors="coerce").median()

    result = run_preprocess(raw)

    assert result["clean"].loc[1, "TotalCharges"] == pytest.approx(expected_median)


def test_normalised_columns_span_zero_to_one():
    result = run_preprocess(make_raw())

    for column in tf.NUMERIC_COLS:
        assert result["normalized"][column].min() == pytest.approx(0.0)
        assert result["normalized"][column].max() == pytest.approx(1.0)


def test_ingest_rejects_tiny_dataset(tmp_path):
    path = tmp_path / "tiny.csv"
    make_raw().to_csv(path, index=False)

    with disable_run_logger(), pytest.raises(ValueError, match="Dataset too small"):
        tf.ingest_data.fn(path)


def test_ingest_accepts_exactly_1000_rows(tmp_path):
    path = tmp_path / "minimum_size.csv"
    data = pd.concat([make_raw()] * 167, ignore_index=True).iloc[:1000]
    data.to_csv(path, index=False)

    with disable_run_logger():
        ingested = tf.ingest_data.fn(path)

    assert len(ingested) == 1000


def test_preprocessing_does_not_mutate_input():
    raw = make_raw()
    original = raw.copy(deep=True)

    run_preprocess(raw)

    pd.testing.assert_frame_equal(raw, original)


def test_summary_counts_observed_total_charges_before_imputation():
    result = run_preprocess(make_raw())

    assert result["summary"].loc["count", "TotalCharges"] == 5


def test_normalization_keeps_clean_data_on_original_scale():
    raw = make_raw()
    result = run_preprocess(raw)

    assert result["clean"]["MonthlyCharges"].equals(raw["MonthlyCharges"])
    assert result["normalized"]["MonthlyCharges"].min() == pytest.approx(0.0)
    assert result["normalized"]["MonthlyCharges"].max() == pytest.approx(1.0)
    assert result["normalized"]["Churn"].equals(raw["Churn"])


def test_complete_input_reports_no_missing_values():
    raw = make_raw()
    raw.loc[1, "TotalCharges"] = "40"

    result = run_preprocess(raw)

    assert result["missing_before"] == {}
    assert result["missing_after"] == 0
