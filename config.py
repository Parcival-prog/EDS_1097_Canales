from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "pointcloud_dataset.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

DATASET_METADATA = {
    "project_id": "AUT-01",
    "project_title": "LIDAR Confidence Decay",
    "dataset_name": "Construction Point Cloud Dataset",
    "is_synthetic": True,
    "disclosure": (
        "Synthetic/simulated point cloud data generated to model LiDAR scan "
        "points, return intensity/confidence, positional noise, missing flags, "
        "and error correction magnitudes."
    ),
    "range_formula": "sqrt(x^2 + y^2 + z^2)",
}

COLUMNS = {
    "group": "cloud_name",
    "x": "x",
    "y": "y",
    "z": "z",
    "intensity": "intensity",
    "normal_x": "normal_x",
    "normal_y": "normal_y",
    "normal_z": "normal_z",
    "noise": "noise_level",
    "missing_flag": "missing_flag",
    "correction": "correction_magnitude",
    "range": "range",
    "scan_step": "scan_step",
}

DEFAULT_GROUP_A = "Cloud_3"
DEFAULT_GROUP_B = "Cloud_20"