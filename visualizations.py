from pathlib import Path

import matplotlib.animation as animation
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import COLUMNS, DATASET_METADATA, OUTPUT_DIR
from processing import compare_two_groups, compute_range_decay_bins


def _ensure_output_dir(output_dir: Path = OUTPUT_DIR) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def _save_animation(anim: animation.FuncAnimation, out_path: Path, fps: int = 8) -> Path:
    suffix = out_path.suffix.lower()
    if suffix == ".mp4" and animation.writers.is_available("ffmpeg"):
        writer = animation.FFMpegWriter(fps=fps)
    else:
        out_path = out_path.with_suffix(".gif")
        writer = animation.PillowWriter(fps=fps)
    anim.save(out_path, writer=writer)
    return out_path


def generate_static_charts(
    df: pd.DataFrame,
    group_a: str,
    group_b: str,
    output_dir: Path = OUTPUT_DIR,
    bins: int = 8,
) -> dict[str, Path]:
    """Generate the 3 static visualizations for AUT-01."""
    out_dir = _ensure_output_dir(output_dir)
    paths: dict[str, Path] = {}

    # 1. Static Graph 1: Intensity / Confidence vs. Range with linear decay trend
    fig, ax = plt.subplots(figsize=(8, 5))
    valid_df = df.dropna(subset=[COLUMNS["range"], COLUMNS["intensity"]])
    ax.scatter(
        valid_df[COLUMNS["range"]],
        valid_df[COLUMNS["intensity"]],
        alpha=0.45,
        s=18,
        label="Point observations",
    )
    if len(valid_df) > 1:
        coeffs = np.polyfit(valid_df[COLUMNS["range"]], valid_df[COLUMNS["intensity"]], deg=1)
        x_line = np.linspace(valid_df[COLUMNS["range"]].min(), valid_df[COLUMNS["range"]].max(), 100)
        ax.plot(x_line, np.polyval(coeffs, x_line), linewidth=2, linestyle="--", label="Linear trend")

    ax.set_title(f"{DATASET_METADATA['project_id']}: Intensity vs. Computed Range (Synthetic Data)")
    ax.set_xlabel("Computed Euclidean Range r = sqrt(x^2 + y^2 + z^2)")
    ax.set_ylabel("Intensity / Confidence")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    p1 = out_dir / "static_intensity_vs_range.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    paths["intensity_vs_range"] = p1

    # 2. Static Graph 2: Two-Group Comparison (Group A vs. Group B)
    comp = compare_two_groups(df, group_a=group_a, group_b=group_b, bins=bins)
    sum_a = comp["group_a"]["summary"]
    sum_b = comp["group_b"]["summary"]

    metrics = ["intensity_mean", "noise_mean", "correction_mean"]
    labels = ["Mean Intensity", "Mean Noise", "Mean Correction"]
    vals_a = [sum_a[m] or 0.0 for m in metrics]
    vals_b = [sum_b[m] or 0.0 for m in metrics]

    x_idx = np.arange(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x_idx - width / 2, vals_a, width, label=group_a)
    ax.bar(x_idx + width / 2, vals_b, width, label=group_b)
    ax.set_title(f"Scan Comparison: {group_a} vs. {group_b}")
    ax.set_xticks(x_idx)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Mean Value")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    p2 = out_dir / "static_group_comparison.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    paths["group_comparison"] = p2

    # 3. Static Graph 3: Binned Range Decay Curve
    decay_df = compute_range_decay_bins(valid_df, bins=bins).dropna(subset=["range_mid", "intensity_mean"])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(
        decay_df["range_mid"],
        decay_df["intensity_mean"],
        marker="o",
        linewidth=2,
        label="Mean Intensity by Range Bin",
    )
    ax.set_title("Confidence / Intensity Decay Across Range Bins")
    ax.set_xlabel("Bin Midpoint Range")
    ax.set_ylabel("Mean Intensity")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    p3 = out_dir / "static_decay_bins.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    paths["decay_bins"] = p3

    return paths


def generate_animations(
    df: pd.DataFrame,
    group_a: str,
    group_b: str,
    output_dir: Path = OUTPUT_DIR,
    max_frames: int = 60,
) -> dict[str, Path]:
    """Generate the 2 animations for AUT-01."""
    out_dir = _ensure_output_dir(output_dir)
    paths: dict[str, Path] = {}

    ordered = df.sort_values([COLUMNS["scan_step"], COLUMNS["group"]]).reset_index(drop=True)
    steps = sorted(ordered[COLUMNS["scan_step"]].unique().tolist())[:max_frames]
    if not steps:
        steps = [0]

    # 1. Animation 1: Progressive Range vs. Intensity across scan steps
    fig1, ax1 = plt.subplots(figsize=(8, 5))
    x_min, x_max = ordered[COLUMNS["range"]].min(), ordered[COLUMNS["range"]].max()
    y_min, y_max = ordered[COLUMNS["intensity"]].min(), ordered[COLUMNS["intensity"]].max()
    ax1.set_xlim(x_min * 0.95 if x_min > 0 else 0, x_max * 1.05)
    ax1.set_ylim(max(0.0, y_min - 0.05), min(1.05, y_max + 0.05))
    ax1.set_title("Scan Progression: Range vs. Intensity")
    ax1.set_xlabel("Computed Range")
    ax1.set_ylabel("Intensity")
    ax1.grid(True, alpha=0.25)
    scat = ax1.scatter([], [], s=20, alpha=0.75)
    step_text = ax1.text(0.02, 0.94, "", transform=ax1.transAxes)

    def update_sweep(frame_idx: int):
        current_step = steps[frame_idx]
        sub = ordered[ordered[COLUMNS["scan_step"]] <= current_step]
        coords = np.column_stack([sub[COLUMNS["range"]], sub[COLUMNS["intensity"]]])
        scat.set_offsets(coords)
        step_text.set_text(f"Scan step <= {current_step} (n={len(sub)})")
        return scat, step_text

    anim1 = animation.FuncAnimation(
        fig1, update_sweep, frames=len(steps), interval=120, blit=True
    )
    a1_path = _save_animation(anim1, out_dir / "anim_range_sweep.gif", fps=8)
    plt.close(fig1)
    paths["range_sweep"] = a1_path

    # 2. Animation 2: Group A vs. Group B cumulative mean intensity over scan steps
    sub_a = df[df[COLUMNS["group"]] == group_a].sort_values(COLUMNS["scan_step"])
    sub_b = df[df[COLUMNS["group"]] == group_b].sort_values(COLUMNS["scan_step"])
    n_frames = max(1, min(max_frames, max(len(sub_a), len(sub_b))))

    fig2, ax2 = plt.subplots(figsize=(8, 5))
    ax2.set_xlim(1, n_frames)
    ax2.set_ylim(0.0, 1.0)
    ax2.set_title(f"Cumulative Intensity Trajectory: {group_a} vs. {group_b}")
    ax2.set_xlabel("Point Index in Scan")
    ax2.set_ylabel("Cumulative Mean Intensity")
    ax2.grid(True, alpha=0.25)

    line_a, = ax2.plot([], [], marker="o", markersize=3, label=group_a)
    line_b, = ax2.plot([], [], marker="s", markersize=3, label=group_b)
    ax2.legend()

    cum_a = sub_a[COLUMNS["intensity"]].expanding().mean().reset_index(drop=True)
    cum_b = sub_b[COLUMNS["intensity"]].expanding().mean().reset_index(drop=True)

    def update_groups(frame_idx: int):
        idx_a = min(frame_idx + 1, len(cum_a))
        idx_b = min(frame_idx + 1, len(cum_b))
        line_a.set_data(np.arange(1, idx_a + 1), cum_a.iloc[:idx_a].values)
        line_b.set_data(np.arange(1, idx_b + 1), cum_b.iloc[:idx_b].values)
        return line_a, line_b

    anim2 = animation.FuncAnimation(
        fig2, update_groups, frames=n_frames, interval=120, blit=True
    )
    a2_path = _save_animation(anim2, out_dir / "anim_group_evolution.gif", fps=8)
    plt.close(fig2)
    paths["group_evolution"] = a2_path

    return paths