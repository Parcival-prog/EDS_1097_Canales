import numpy as np
import pandas as pd

from config import COLUMNS, DATA_PATH


def load_pointcloud_data(csv_path=DATA_PATH, include_missing=True) -> pd.DataFrame:
    """Load point cloud CSV, validate schema, and compute derived range and scan step."""
    df = pd.read_csv(csv_path)

    required_cols = [
        COLUMNS["group"],
        COLUMNS["x"],
        COLUMNS["y"],
        COLUMNS["z"],
        COLUMNS["intensity"],
        COLUMNS["noise"],
        COLUMNS["missing_flag"],
        COLUMNS["correction"],
    ]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    df = df.copy()
    numeric_cols = [
        COLUMNS["x"],
        COLUMNS["y"],
        COLUMNS["z"],
        COLUMNS["intensity"],
        COLUMNS["noise"],
        COLUMNS["missing_flag"],
        COLUMNS["correction"],
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=[COLUMNS["group"], COLUMNS["x"], COLUMNS["y"], COLUMNS["z"], COLUMNS["intensity"]])

    df[COLUMNS["range"]] = np.sqrt(
        df[COLUMNS["x"]] ** 2 + df[COLUMNS["y"]] ** 2 + df[COLUMNS["z"]] ** 2
    )
    df[COLUMNS["scan_step"]] = df.groupby(COLUMNS["group"]).cumcount()

    if not include_missing:
        df = df[df[COLUMNS["missing_flag"]] == 0].copy()

    return df.reset_index(drop=True)


def get_available_groups(df: pd.DataFrame) -> list[str]:
    """Return sorted unique cloud_name identifiers."""
    return sorted(df[COLUMNS["group"]].dropna().astype(str).unique().tolist())


def filter_pointcloud_data(
    df: pd.DataFrame,
    group_name: str | None = None,
    min_range: float | None = None,
    max_range: float | None = None,
    exclude_missing: bool = False,
) -> pd.DataFrame:
    """Filter point cloud records by cloud_name, range bounds, and missing flag."""
    filtered = df.copy()

    if group_name and group_name != "ALL":
        filtered = filtered[filtered[COLUMNS["group"]] == group_name]

    if min_range is not None:
        filtered = filtered[filtered[COLUMNS["range"]] >= float(min_range)]

    if max_range is not None:
        filtered = filtered[filtered[COLUMNS["range"]] <= float(max_range)]

    if exclude_missing:
        filtered = filtered[filtered[COLUMNS["missing_flag"]] == 0]

    return filtered.reset_index(drop=True)