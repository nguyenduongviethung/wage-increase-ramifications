"""Employee dataset loading and validation."""

from pathlib import Path

import pandas as pd
import streamlit as st

from src.config import DATA_PATH, DEPARTMENT_COLUMN, RATE_COLUMN, SERVICE_COLUMN


@st.cache_data
def load_employee_data(data_path: Path = DATA_PATH) -> pd.DataFrame:
    """Load and validate the employee wage CSV."""
    employees = pd.read_csv(data_path)
    required_columns = {RATE_COLUMN, SERVICE_COLUMN, DEPARTMENT_COLUMN}
    missing_columns = required_columns.difference(employees.columns)
    if missing_columns:
        raise ValueError(
            f"CSV is missing required columns: {', '.join(sorted(missing_columns))}"
        )
    if employees[list(required_columns)].isna().any().any():
        raise ValueError(
            "CSV contains missing wages, service years, or department values."
        )
    return employees
