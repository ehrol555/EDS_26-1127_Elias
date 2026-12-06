
import pandas as pd
import json
from pathlib import Path

FILE_PATH = "data/processed/lidar_dataset.csv"
OUTPUT_PATH = "outputs/tables/data_quality.json"

total = 0
zero_intensity = 0
very_short_range = 0
zero_range = 0
missing_values = 0
unique_frames = set()

retained_measurements = 0
missing_rows = 0
invalid_range_rows = 0
invalid_intensity_rows = 0
excluded_measurements = 0

# Track complete rows to check duplicates across chunks
seen_rows = set()
duplicate_rows = 0

print("Inspecting LiDAR measurements...\n")

required_columns = [
    "frame_id",
    "range_m",
    "intensity_raw_16bit"
]

for chunk in pd.read_csv(
    FILE_PATH,
    usecols=required_columns,
    chunksize=100_000
):

    total += len(chunk)

    # Data quality indicators
    zero_intensity += (
        chunk["intensity_raw_16bit"] == 0
    ).sum()

    very_short_range += (
        chunk["range_m"] < 0.1
    ).sum()

    zero_range += (
        chunk["range_m"] == 0
    ).sum()

    missing_values += chunk.isna().sum().sum()

    unique_frames.update(
        chunk["frame_id"].dropna().unique()
    )

    # Identify missing rows
    missing_mask = chunk.isna().any(axis=1)
    missing_rows += missing_mask.sum()

    # Identify invalid range values
    invalid_range_mask = (
        chunk["range_m"].isna() |
        (chunk["range_m"] <= 0)
    )

    invalid_range_rows += invalid_range_mask.sum()

    # Identify invalid intensity values
    invalid_intensity_mask = (
        chunk["intensity_raw_16bit"].isna() |
        (chunk["intensity_raw_16bit"] < 0)
    )

    invalid_intensity_rows += invalid_intensity_mask.sum()

    # Check duplicates across all chunks
    for row in chunk.itertuples(index=False, name=None):

        row_key = tuple(
            None if pd.isna(value) else value
            for value in row
        )

        if row_key in seen_rows:
            duplicate_rows += 1
        else:
            seen_rows.add(row_key)

    # Identify valid measurements
    valid_rows = (
        chunk.notna().all(axis=1) &
        (chunk["range_m"] > 0) &
        (chunk["intensity_raw_16bit"] >= 0)
    )

    retained_measurements += valid_rows.sum()

# Calculate excluded measurements
excluded_measurements = total - retained_measurements

# Prepare report
results = {
    "total_measurements": int(total),
    "unique_frames": int(len(unique_frames)),

    "missing_values": int(missing_values),
    "missing_rows": int(missing_rows),

    "zero_intensity": int(zero_intensity),
    "zero_intensity_percentage": round(
        zero_intensity / total * 100, 4
    ) if total else 0,

    "very_short_range": int(very_short_range),
    "very_short_range_percentage": round(
        very_short_range / total * 100, 4
    ) if total else 0,

    "zero_range": int(zero_range),

    "invalid_range_rows": int(invalid_range_rows),
    "invalid_intensity_rows": int(invalid_intensity_rows),

    "duplicate_rows": int(duplicate_rows),

    "retained_measurements": int(retained_measurements),
    "excluded_measurements": int(excluded_measurements),

    "cleaning_rules": {
        "missing_values": "Exclude rows with missing required values",
        "range": "Retain measurements with range greater than 0",
        "intensity": "Retain measurements with intensity greater than or equal to 0",
        "zero_intensity": "Flagged but retained",
        "very_short_range": "Flagged but retained",
        "duplicates": "Counted but not automatically removed"
    }
}

# Create output directory
Path(OUTPUT_PATH).parent.mkdir(
    parents=True,
    exist_ok=True
)

# Save JSON report
with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4)

# Display report
print("DATA QUALITY AND CLEANING REPORT")
print("--------------------------------")

for key, value in results.items():

    if isinstance(value, dict):
        print(f"\n{key.upper()}")

        for rule, description in value.items():
            print(f"{rule}: {description}")

    elif isinstance(value, int):
        print(f"{key}: {value:,}")

    else:
        print(f"{key}: {value}")

print("\nReport saved to:", OUTPUT_PATH)
print("Inspection complete!")
