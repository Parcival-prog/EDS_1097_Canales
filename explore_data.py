import numpy as np
import pandas as pd

CSV_PATH = "pointcloud_dataset.csv"

df = pd.read_csv(CSV_PATH)
df["range"] = np.sqrt(df["x"] ** 2 + df["y"] ** 2 + df["z"] ** 2)
df["scan_step"] = df.groupby("cloud_name").cumcount()

print("Dataset shape:", df.shape)
print("Null counts:\n", df.isnull().sum()[df.isnull().sum() > 0])
print("\nUnique cloud_name count:", df["cloud_name"].nunique())
print("\nPer-cloud summary:")
summary = df.groupby("cloud_name").agg(
    points=("x", "count"),
    missing_points=("missing_flag", "sum"),
    range_min=("range", "min"),
    range_max=("range", "max"),
    range_mean=("range", "mean"),
    intensity_mean=("intensity", "mean"),
    noise_mean=("noise_level", "mean"),
    correction_mean=("correction_magnitude", "mean"),
)
print(summary.to_string())
