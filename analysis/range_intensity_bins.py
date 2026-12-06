
import pandas as pd
import numpy as np
from pathlib import Path

FILE_PATH = "data/processed/lidar_dataset.csv"

OUTPUT_PATH = "outputs/tables/range_intensity_summary.csv"
FRAME_OUTPUT_PATH = "outputs/tables/frame_range_intensity_summary.csv"

# Create 1-meter distance intervals
bins = np.arange(0, 56, 1)

range_results = []
frame_results = []

print("Analyzing LiDAR intensity by distance and frame...\n")


def calculate_group_statistics(data, group_columns):
    """
    Calculate count, mean, and sample standard deviation
    for each group within one dataset chunk.
    """

    grouped = data.groupby(
        group_columns,
        observed=True
    )["intensity_raw_16bit"].agg(
        count="count",
        mean="mean",
        std="std"
    )

    return grouped


def combine_statistics(results, group_columns):
    """
    Combine chunk-level statistics using a numerically
    stable parallel variance calculation.
    """

    combined = pd.concat(results)

    summary = combined.reset_index()

    grouped = summary.groupby(
        group_columns,
        observed=True
    )

    # Combine counts and weighted means
    total = grouped["count"].sum()

    weighted_sum = (
        summary["mean"] * summary["count"]
    )

    summary["weighted_sum"] = weighted_sum

    total_sum = grouped["weighted_sum"].sum()

    mean = total_sum / total

    # Combine within-chunk and between-chunk variance
    summary["within_variance"] = (
        (summary["count"] - 1) * summary["std"].fillna(0) ** 2
    )

    summary["between_variance"] = (
        summary["count"] * (summary["mean"] -
        summary.groupby(group_columns, observed=True)["mean"].transform(
            lambda x: np.average(
                x,
                weights=summary.loc[x.index, "count"]
            )
        )) ** 2
    )

    within = grouped["within_variance"].sum()
    between = grouped["between_variance"].sum()

    variance = (within + between) / (total - 1)

    result = pd.DataFrame({
        "count": total,
        "mean_intensity": mean,
        "std_intensity": np.sqrt(variance.clip(lower=0))
    })

    result.loc[
        result["count"] < 2,
        "std_intensity"
    ] = np.nan

    return result.reset_index()


print("Reading dataset in chunks...")

for chunk in pd.read_csv(
    FILE_PATH,
    usecols=[
        "frame_id",
        "range_m",
        "intensity_raw_16bit"
    ],
    chunksize=100_000
):

    chunk = chunk.dropna(
        subset=[
            "frame_id",
            "range_m",
            "intensity_raw_16bit"
        ]
    ).copy()

    chunk["range_bin"] = pd.cut(
        chunk["range_m"],
        bins=bins,
        right=False
    )

    chunk = chunk.dropna(subset=["range_bin"])

    # Overall distance-based statistics
    range_grouped = calculate_group_statistics(
        chunk,
        ["range_bin"]
    )

    range_results.append(range_grouped)

    # Frame and distance-based statistics
    frame_grouped = calculate_group_statistics(
        chunk,
        ["frame_id", "range_bin"]
    )

    frame_results.append(frame_grouped)


print("Combining statistical results...")

range_summary = combine_statistics(
    range_results,
    ["range_bin"]
)

frame_summary = combine_statistics(
    frame_results,
    ["frame_id", "range_bin"]
)


# Create output directories
Path(OUTPUT_PATH).parent.mkdir(
    parents=True,
    exist_ok=True
)

# Save summaries
range_summary.to_csv(
    OUTPUT_PATH,
    index=False
)

frame_summary.to_csv(
    FRAME_OUTPUT_PATH,
    index=False
)


print("\nOVERALL DISTANCE-BASED INTENSITY SUMMARY")
print("----------------------------------------")
print(range_summary.head(15).to_string(index=False))

print("\nFRAME-BASED INTENSITY SUMMARY")
print("-----------------------------")
print(frame_summary.head(15).to_string(index=False))

print("\nSaved files:")
print(OUTPUT_PATH)
print(FRAME_OUTPUT_PATH)

print("\nAnalysis complete!")
