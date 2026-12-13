"""Load the simulated dataset."""

from pathlib import Path

import pandas as pd

from . import config


def load_companies(path: Path = config.DATA_PATH) -> pd.DataFrame:
    """Read the company file and check it has the expected shape."""
    if not Path(path).exists():
        raise FileNotFoundError(
            f"{path} not found. Run: python scripts/generate_data.py"
        )
    data = pd.read_csv(path)

    missing = [c for c in config.ALL_COLUMNS if c not in data.columns]
    if missing:
        raise ValueError(f"Data file is missing columns: {', '.join(missing)}")
    if data["company_id"].duplicated().any():
        raise ValueError("Data file has duplicate company_id values")
    return data
