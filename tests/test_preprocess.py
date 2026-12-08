"""Unit tests for ingestion and preprocessing (Naveen). Write the five tests from TASK.md below.

Run:  pytest tests -q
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


# TODO: write your five tests here (names are in TASK.md)
