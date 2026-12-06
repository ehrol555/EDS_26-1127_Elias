
import pandas as pd
import json
from pathlib import Path

FILE_PATH = "data/processed/lidar_dataset.csv"
OUTPUT_PATH = "outputs/tables/statistics.json"

columns = ["range_m", "intensity_raw_16bit", "frame_id"]

# Read dataset in chunks
data = []

for chunk in pd.read_csv(
    FILE_PATH,
    usecols=columns,
    chunksize=100_000
):
    data.append(chunk)

df = pd.concat(data, ignore_index=True)

# Calculate statistics
range_stats = df["range_m"].describe()
intensity_stats = df["intensity_raw_16bit"].describe()

# Calculate skewness and interquartile range
range_skewness = df["range_m"].skew()
intensity_skewness = df["intensity_raw_16bit"].skew()

range_iqr = (
    df["range_m"].quantile(0.75) -
    df["range_m"].quantile(0.25)
)

intensity_iqr = (
    df["intensity_raw_16bit"].quantile(0.75) -
    df["intensity_raw_16bit"].quantile(0.25)
)

# Calculate outlier boundaries using the IQR method
range_q1 = df["range_m"].quantile(0.25)
range_q3 = df["range_m"].quantile(0.75)

intensity_q1 = df["intensity_raw_16bit"].quantile(0.25)
intensity_q3 = df["intensity_raw_16bit"].quantile(0.75)

range_lower_bound = range_q1 - (1.5 * range_iqr)
range_upper_bound = range_q3 + (1.5 * range_iqr)

intensity_lower_bound = intensity_q1 - (1.5 * intensity_iqr)
intensity_upper_bound = intensity_q3 + (1.5 * intensity_iqr)

# Count potential outliers
range_outliers = (
    (df["range_m"] < range_lower_bound) |
    (df["range_m"] > range_upper_bound)
).sum()

intensity_outliers = (
    (df["intensity_raw_16bit"] < intensity_lower_bound) |
    (df["intensity_raw_16bit"] > intensity_upper_bound)
).sum()

correlation = df["range_m"].corr(
    df["intensity_raw_16bit"]
)

# Prepare results
results = {
    "total_measurements": int(len(df)),
    "unique_frames": int(df["frame_id"].nunique()),

    "range": {
        "mean": float(range_stats["mean"]),
        "median": float(range_stats["50%"]),
        "std": float(range_stats["std"]),
        "min": float(range_stats["min"]),
        "max": float(range_stats["max"]),
        "variance": float(df["range_m"].var()),
        "skewness": float(range_skewness),
        "iqr": float(range_iqr),

        "outliers": {
            "count": int(range_outliers),
            "lower_bound": float(range_lower_bound),
            "upper_bound": float(range_upper_bound)
        }
    },

    "intensity": {
        "mean": float(intensity_stats["mean"]),
        "median": float(intensity_stats["50%"]),
        "std": float(intensity_stats["std"]),
        "min": float(intensity_stats["min"]),
        "max": float(intensity_stats["max"]),
        "variance": float(df["intensity_raw_16bit"].var()),
        "skewness": float(intensity_skewness),
        "iqr": float(intensity_iqr),

        "outliers": {
            "count": int(intensity_outliers),
            "lower_bound": float(intensity_lower_bound),
            "upper_bound": float(intensity_upper_bound)
        }
    },

    "correlation": float(correlation)
}

# Save results
Path(OUTPUT_PATH).parent.mkdir(
    parents=True,
    exist_ok=True
)

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4)

print("STATISTICAL ANALYSIS COMPLETED")
print(f"Total measurements: {len(df):,}")
print(f"Pearson correlation: {correlation:.4f}")
print(f"Results saved to: {OUTPUT_PATH}")
