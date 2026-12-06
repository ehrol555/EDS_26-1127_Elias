
import json
import numpy as np
import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "data" / "processed" / "lidar_dataset.csv"
STATISTICS_PATH = BASE_DIR / "outputs" / "tables" / "statistics.json"
OUTPUT_PATH = BASE_DIR / "outputs" / "tables" / "correlation_validation.json"

if not DATASET_PATH.exists():
    raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

if not STATISTICS_PATH.exists():
    raise FileNotFoundError(f"Statistics file not found: {STATISTICS_PATH}")

# Load previous correlation result
with open(STATISTICS_PATH, "r", encoding="utf-8") as file:
    previous_statistics = json.load(file)

previous_correlation = previous_statistics["correlation"]

# Required dataset columns
range_column = "range_m"
intensity_column = "intensity_raw_16bit"

# Running statistics for online Pearson correlation
count = 0
mean_x = 0.0
mean_y = 0.0
sum_xx = 0.0
sum_yy = 0.0
sum_xy = 0.0

print("INDEPENDENT CORRELATION VALIDATION STARTED")
print(f"Dataset: {DATASET_PATH.name}")

for chunk in pd.read_csv(DATASET_PATH, chunksize=100_000):

    x = pd.to_numeric(
        chunk[range_column], errors="coerce"
    ).to_numpy(dtype=np.float64)

    y = pd.to_numeric(
        chunk[intensity_column], errors="coerce"
    ).to_numpy(dtype=np.float64)

    valid = np.isfinite(x) & np.isfinite(y)

    x = x[valid]
    y = y[valid]

    chunk_count = len(x)

    if chunk_count == 0:
        continue

    chunk_mean_x = float(np.mean(x))
    chunk_mean_y = float(np.mean(y))

    centered_x = x - chunk_mean_x
    centered_y = y - chunk_mean_y

    chunk_xx = float(np.dot(centered_x, centered_x))
    chunk_yy = float(np.dot(centered_y, centered_y))
    chunk_xy = float(np.dot(centered_x, centered_y))

    if count == 0:
        count = chunk_count
        mean_x = chunk_mean_x
        mean_y = chunk_mean_y
        sum_xx = chunk_xx
        sum_yy = chunk_yy
        sum_xy = chunk_xy
        continue

    combined_count = count + chunk_count

    delta_x = chunk_mean_x - mean_x
    delta_y = chunk_mean_y - mean_y

    weight = count * chunk_count / combined_count

    sum_xx += chunk_xx + delta_x * delta_x * weight
    sum_yy += chunk_yy + delta_y * delta_y * weight
    sum_xy += chunk_xy + delta_x * delta_y * weight

    mean_x += delta_x * chunk_count / combined_count
    mean_y += delta_y * chunk_count / combined_count

    count = combined_count

if count < 2:
    raise ValueError("Not enough valid measurements.")

if sum_xx <= 0 or sum_yy <= 0:
    raise ValueError("Correlation cannot be calculated.")

independent_correlation = sum_xy / np.sqrt(sum_xx * sum_yy)

difference = abs(
    independent_correlation - previous_correlation
)

tolerance = 1e-10

results = {
    "dataset": DATASET_PATH.name,
    "valid_measurements": int(count),
    "independent_pearson_correlation": float(independent_correlation),
    "previous_pearson_correlation": float(previous_correlation),
    "absolute_difference": float(difference),
    "tolerance": tolerance,
    "correlation_matches": bool(difference <= tolerance)
}

results["validation_passed"] = results["correlation_matches"]

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4)

print("\nINDEPENDENT CORRELATION VALIDATION COMPLETED")
print(f"Valid measurements: {count:,}")
print(f"Independent correlation: {independent_correlation:.12f}")
print(f"Previous correlation: {previous_correlation:.12f}")
print(f"Absolute difference: {difference:.12e}")
print(f"Correlation matches: {results['correlation_matches']}")
print(f"Validation passed: {results['validation_passed']}")
print(f"Saved to: {OUTPUT_PATH}")
