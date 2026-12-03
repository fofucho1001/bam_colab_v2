"""Custom treatment functions for the "Custom Functions" tab of the read page.

To add one, write a function below the registry code and put @register("Label") above it.

  * It receives a copy of the data the visitor selected (dataset + filters + max rows)
    as a pandas DataFrame.
  * It returns a pandas DataFrame (shown as a downloadable table) or a plotly figure.
  * Raise ValueError("...") to show a message, e.g. when required columns are missing.

After editing, rebuild the app:  docker compose up -d --build app
"""
from __future__ import annotations

from typing import Callable

import pandas as pd

FUNCTIONS: dict[str, Callable] = {}


def register(label: str):
    """Add the decorated function to the list shown in the web page."""
    def decorator(func: Callable) -> Callable:
        FUNCTIONS[label] = func
        return func
    return decorator


# ---------------------------------------------------------------- functions

@register("Summary statistics")
def summary_statistics(df: pd.DataFrame) -> pd.DataFrame:
    """Count, mean, spread and range of every numeric column."""
    numeric = df.select_dtypes("number")
    if numeric.empty:
        raise ValueError("The selected data has no numeric columns.")
    return numeric.describe().T.rename_axis("column").reset_index()
