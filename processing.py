import numpy as np
import pandas as pd

from config import COLUMNS


def summarize_group(df: pd.DataFrame) -> dict:
    """Compute core LiDAR confidence and decay metrics for a data subset."""
    if df.empty:
        return {
            "count": 0,
            "missing_count": 0,
            "missing_rate": 0.0,
            "range_mean": None,
            "range_max": None,
            "intensity_mean": None,
            "intensity_std": None,
            "noise_mean": None,
            "correction_mean": None,
            "range_intensity_corr": None,
        }

    range_vals = df[COLUMNS["range"]]
    intensity_vals = df[COLUMNS["intensity"]]
    corr = (
        float(range_vals.corr(intensity_vals))
        if range_vals.nunique() > 1 and intensity_vals.nunique() > 1
        else 0.0
    )

    missing_count = int(df[COLUMNS["missing_flag"]].sum())
    count = int(len(df))

    return {
        "count": count,
        "missing_count": missing_count,
        "missing_rate": float(missing_count / count) if count else 0.0,
        "range_mean": float(range_vals.mean()),
        "range_max": float(range_vals.max()),
        "intensity_mean": float(intensity_vals.mean()),
        "intensity_std": float(intensity_vals.std()),
        "noise_mean": float(df[COLUMNS["noise"]].mean()),
        "correction_mean": float(df[COLUMNS["correction"]].mean()),
        "range_intensity_corr": corr,
    }


def compute_range_decay_bins(df: pd.DataFrame, bins: int = 8) -> pd.DataFrame:
    """Bin points by Euclidean range to measure intensity/confidence decay with distance."""
    if df.empty:
        return pd.DataFrame(
            columns=["range_bin", "count", "range_mid", "intensity_mean", "noise_mean", "correction_mean"]
        )

    working = df.copy()
    working["range_bin"] = pd.cut(working[COLUMNS["range"]], bins=bins)

    grouped = (
        working.groupby("range_bin", observed=False)
        .agg(
            count=(COLUMNS["range"], "count"),
            range_mid=(COLUMNS["range"], "mean"),
            intensity_mean=(COLUMNS["intensity"], "mean"),
            intensity_std=(COLUMNS["intensity"], "std"),
            noise_mean=(COLUMNS["noise"], "mean"),
            correction_mean=(COLUMNS["correction"], "mean"),
        )
        .reset_index()
    )
    grouped["range_bin_label"] = grouped["range_bin"].astype(str)
    return grouped


def compare_two_groups(
    df: pd.DataFrame,
    group_a: str,
    group_b: str,
    bins: int = 8,
) -> dict:
    """Compare two cloud_name groups across summary metrics and range-decay bins."""
    df_a = df[df[COLUMNS["group"]] == group_a].copy()
    df_b = df[df[COLUMNS["group"]] == group_b].copy()

    summary_a = summarize_group(df_a)
    summary_b = summarize_group(df_b)

    delta = {
        "intensity_mean_diff": (
            (summary_b["intensity_mean"] - summary_a["intensity_mean"])
            if summary_a["intensity_mean"] is not None and summary_b["intensity_mean"] is not None
            else None
        ),
        "range_mean_diff": (
            (summary_b["range_mean"] - summary_a["range_mean"])
            if summary_a["range_mean"] is not None and summary_b["range_mean"] is not None
            else None
        ),
        "noise_mean_diff": (
            (summary_b["noise_mean"] - summary_a["noise_mean"])
            if summary_a["noise_mean"] is not None and summary_b["noise_mean"] is not None
            else None
        ),
    }

    return {
        "group_a": {"name": group_a, "summary": summary_a, "decay_bins": compute_range_decay_bins(df_a, bins=bins)},
        "group_b": {"name": group_b, "summary": summary_b, "decay_bins": compute_range_decay_bins(df_b, bins=bins)},
        "comparison_delta": delta,
    }