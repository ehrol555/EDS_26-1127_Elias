
import json
import numpy as np
import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs" / "tables"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Locate dataset
DATASET_PATH = DATA_DIR / "processed" / "lidar_dataset.csv"

if not DATASET_PATH.exists():
    raise FileNotFoundError(
        f"Processed dataset not found: {DATASET_PATH}"
    )

if DATASET_PATH.stat().st_size == 0:
    raise ValueError("The processed dataset is empty.")

print("STATISTICAL VALIDATION STARTED")
print(f"Dataset: {DATASET_PATH.name}")

# Load existing statistics
statistics_path = OUTPUT_DIR / "statistics.json"

if not statistics_path.exists():
    raise FileNotFoundError(
        "statistics.json not found. Run statistics.py first."
    )

with open(statistics_path, "r", encoding="utf-8") as file:
    statistics = json.load(file)

# Validate raw dataset
total_rows = 0
range_missing = 0
intensity_missing = 0
range_non_finite = 0
intensity_non_finite = 0
range_negative = 0
intensity_negative = 0

range_sum = 0.0
intensity_sum = 0.0

range_min = float("inf")
range_max = float("-inf")
intensity_min = float("inf")
intensity_max = float("-inf")

for chunk in pd.read_csv(DATASET_PATH, chunksize=100_000):

    # Confirm expected columns
    required_columns = ["range_m", "intensity_raw_16bit"]

    for column in required_columns:
        if column not in chunk.columns:
            raise KeyError(
                f"Required column '{column}' not found."
            )

    ranges = pd.to_numeric(
        chunk["range_m"], errors="coerce"
    )

    intensities = pd.to_numeric(
        chunk["intensity_raw_16bit"], errors="coerce"
    )

    range_missing += int(ranges.isna().sum())
    intensity_missing += int(intensities.isna().sum())

    range_values = ranges.to_numpy(dtype=float)
    intensity_values = intensities.to_numpy(dtype=float)

    range_finite = np.isfinite(range_values)
    intensity_finite = np.isfinite(intensity_values)

    range_non_finite += int((~range_finite & ~np.isnan(range_values)).sum())
    intensity_non_finite += int((~intensity_finite & ~np.isnan(intensity_values)).sum())

    range_negative += int((range_finite & (range_values < 0)).sum())
    intensity_negative += int((intensity_finite & (intensity_values < 0)).sum())

    valid_range = range_values[range_finite]
    valid_intensity = intensity_values[intensity_finite]

    if len(valid_range):
        range_sum += valid_range.sum()
        range_min = min(range_min, valid_range.min())
        range_max = max(range_max, valid_range.max())

    if len(valid_intensity):
        intensity_sum += valid_intensity.sum()
        intensity_min = min(intensity_min, valid_intensity.min())
        intensity_max = max(intensity_max, valid_intensity.max())

    total_rows += len(chunk)

# Independent basic validation
results = {
    "dataset": DATASET_PATH.name,
    "total_rows": total_rows,
    "range": {
        "missing": range_missing,
        "non_finite": range_non_finite,
        "negative": range_negative,
        "minimum": range_min if range_min != float("inf") else None,
        "maximum": range_max if range_max != float("-inf") else None,
        "mean": range_sum / (total_rows - range_missing - range_non_finite)
        if total_rows - range_missing - range_non_finite > 0 else None
    },
    "intensity": {
        "missing": intensity_missing,
        "non_finite": intensity_non_finite,
        "negative": intensity_negative,
        "minimum": intensity_min if intensity_min != float("inf") else None,
        "maximum": intensity_max if intensity_max != float("-inf") else None,
        "mean": intensity_sum / (total_rows - intensity_missing - intensity_non_finite)
        if total_rows - intensity_missing - intensity_non_finite > 0 else None
    }
}

# Compare with existing statistics
results["checks"] = {
    "row_count_matches": bool(
        total_rows == statistics.get("total_measurements")
    ),
    "range_min_matches": bool(
        results["range"]["minimum"] is not None
        and np.isclose(
            results["range"]["minimum"],
            statistics["range"]["min"]
        )
    ),
    "range_max_matches": bool(
        results["range"]["maximum"] is not None
        and np.isclose(
            results["range"]["maximum"],
            statistics["range"]["max"]
        )
    ),
    "intensity_min_matches": bool(
        results["intensity"]["minimum"] is not None
        and np.isclose(
            results["intensity"]["minimum"],
            statistics["intensity"]["min"]
        )
    ),
    "intensity_max_matches": bool(
        results["intensity"]["maximum"] is not None
        and np.isclose(
            results["intensity"]["maximum"],
            statistics["intensity"]["max"]
        )
    )
}

results["validation_passed"] = (
    all(results["checks"].values())
    and range_missing == 0
    and intensity_missing == 0
    and range_non_finite == 0
    and intensity_non_finite == 0
    and range_negative == 0
    and intensity_negative == 0
)

# Save results
output_path = OUTPUT_DIR / "statistical_validation.json"

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4)

print("\nSTATISTICAL VALIDATION COMPLETED")
print(f"Total rows: {total_rows:,}")
print(f"Range non-finite values: {range_non_finite:,}")
print(f"Intensity non-finite values: {intensity_non_finite:,}")
print(f"Range negative values: {range_negative:,}")
print(f"Intensity negative values: {intensity_negative:,}")
print(f"Validation passed: {results['validation_passed']}")
print(f"Results saved to: {output_path}")
