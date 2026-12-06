
import pandas as pd
import numpy as np
from pathlib import Path

INPUT_PATH = "outputs/tables/frame_range_intensity_summary.csv"
OUTPUT_PATH = "outputs/tables/frame_comparison_summary.csv"

print("Starting frame comparison analysis...\n")

# Load frame-level summary
df = pd.read_csv(INPUT_PATH)

# Extract numeric distance-bin midpoints
bin_values = df["range_bin"].str.extract(
    r"\[(\d+),\s*(\d+)\)"
).astype(float)

df["distance_midpoint"] = bin_values.mean(axis=1)

# Remove rows without valid intensity values or counts
df = df.dropna(
    subset=["mean_intensity", "count", "distance_midpoint"]
)

df = df[df["count"] > 0].copy()

# Calculate weighted intensity contribution
df["weighted_intensity"] = (
    df["mean_intensity"] * df["count"]
)

# Calculate statistics for each frame
frame_summary = df.groupby("frame_id").agg(
    total_measurements=("count", "sum"),
    unweighted_average_intensity=("mean_intensity", "mean"),
    weighted_intensity_sum=("weighted_intensity", "sum"),
    peak_intensity=("mean_intensity", "max"),
    range_intervals=("range_bin", "count")
).reset_index()

# Calculate weighted average intensity
frame_summary["weighted_average_intensity"] = (
    frame_summary["weighted_intensity_sum"] /
    frame_summary["total_measurements"]
)

# Identify the peak range interval for each frame
peak_rows = df.loc[
    df.groupby("frame_id")["mean_intensity"].idxmax(),
    ["frame_id", "range_bin", "mean_intensity"]
].rename(columns={
    "range_bin": "peak_range_bin",
    "mean_intensity": "peak_mean_intensity"
})

frame_summary = frame_summary.merge(
    peak_rows,
    on="frame_id",
    how="left"
)

# Calculate overall average weighted intensity
overall_weighted_average = (
    frame_summary["weighted_intensity_sum"].sum() /
    frame_summary["total_measurements"].sum()
)

# Compare each frame against the overall weighted average
frame_summary["comparison_to_average"] = np.where(
    frame_summary["weighted_average_intensity"] >
    overall_weighted_average,
    "Above average",
    np.where(
        frame_summary["weighted_average_intensity"] <
        overall_weighted_average,
        "Below average",
        "Equal to average"
    )
)

# Sort by weighted average intensity
frame_summary = frame_summary.sort_values(
    "weighted_average_intensity",
    ascending=False
)

# Remove temporary calculation column
frame_summary = frame_summary.drop(
    columns=["weighted_intensity_sum"]
)

# Save results
Path(OUTPUT_PATH).parent.mkdir(
    parents=True,
    exist_ok=True
)

frame_summary.to_csv(
    OUTPUT_PATH,
    index=False
)

print("FRAME COMPARISON COMPLETED")
print("--------------------------")

print(
    f"Frames analyzed: "
    f"{frame_summary['frame_id'].nunique():,}"
)

print(
    f"Overall weighted average intensity: "
    f"{overall_weighted_average:.2f}"
)

print("\nTOP 10 FRAMES")
print(
    frame_summary.head(10).to_string(index=False)
)

print("\nBOTTOM 10 FRAMES")
print(
    frame_summary.tail(10).to_string(index=False)
)

print(f"\nSaved to: {OUTPUT_PATH}")
print("\nAnalysis complete!")
