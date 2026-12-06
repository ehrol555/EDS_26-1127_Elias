
import json
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    BASE_DIR / "data" / "processed" / "lidar_dataset.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs" / "tables"

OUTPUT_PATH = (
    OUTPUT_DIR / "frame_correlation_summary.csv"
)

CHUNK_SIZE = 100_000


def combine_statistics(stats, count, mean_x, mean_y,
                       m2_x, m2_y, cross):

    if count == 0:
        return stats

    if stats is None:
        return {
            "count": count,
            "mean_x": mean_x,
            "mean_y": mean_y,
            "m2_x": m2_x,
            "m2_y": m2_y,
            "cross": cross
        }

    old_count = stats["count"]
    total = old_count + count

    dx = mean_x - stats["mean_x"]
    dy = mean_y - stats["mean_y"]

    stats["m2_x"] += m2_x + dx**2 * old_count * count / total
    stats["m2_y"] += m2_y + dy**2 * old_count * count / total

    stats["cross"] += (
        cross + dx * dy * old_count * count / total
    )

    stats["mean_x"] += dx * count / total
    stats["mean_y"] += dy * count / total
    stats["count"] = total

    return stats


def calculate_correlation(stats):

    if stats is None or stats["count"] < 2:
        return None

    if stats["m2_x"] <= 0 or stats["m2_y"] <= 0:
        return None

    correlation = (
        stats["cross"]
        / np.sqrt(stats["m2_x"] * stats["m2_y"])
    )

    return float(np.clip(correlation, -1, 1))


def main():

    print("FRAME-LEVEL CORRELATION ANALYSIS STARTED")
    print(f"Dataset: {DATASET_PATH.name}")

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    if DATASET_PATH.stat().st_size == 0:
        raise ValueError("Dataset is empty.")

    frame_stats = {}

    total_valid = 0

    columns = ["frame_id", "range_m", "intensity_raw_16bit"]

    for chunk in pd.read_csv(
        DATASET_PATH,
        usecols=columns,
        chunksize=CHUNK_SIZE
    ):

        chunk["range_m"] = pd.to_numeric(
            chunk["range_m"], errors="coerce"
        )

        chunk["intensity_raw_16bit"] = pd.to_numeric(
            chunk["intensity_raw_16bit"], errors="coerce"
        )

        valid = (
            np.isfinite(chunk["range_m"])
            & np.isfinite(chunk["intensity_raw_16bit"])
        )

        chunk = chunk.loc[valid]

        total_valid += len(chunk)

        for frame_id, group in chunk.groupby("frame_id"):

            x = group["range_m"].to_numpy(dtype=np.float64)
            y = group["intensity_raw_16bit"].to_numpy(
                dtype=np.float64
            )

            count = len(x)

            if count == 0:
                continue

            mean_x = np.mean(x)
            mean_y = np.mean(y)

            centered_x = x - mean_x
            centered_y = y - mean_y

            m2_x = np.sum(centered_x ** 2)
            m2_y = np.sum(centered_y ** 2)
            cross = np.sum(centered_x * centered_y)

            frame_id = str(frame_id)

            frame_stats[frame_id] = combine_statistics(
                frame_stats.get(frame_id),
                count,
                mean_x,
                mean_y,
                m2_x,
                m2_y,
                cross
            )

    results = []

    for frame_id, stats in frame_stats.items():

        results.append({
            "frame_id": frame_id,
            "measurements": stats["count"],
            "pearson_correlation": calculate_correlation(stats)
        })

    results.sort(
        key=lambda row: (
            row["pearson_correlation"] is None,
            row["pearson_correlation"]
            if row["pearson_correlation"] is not None
            else 0
        )
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results_df = pd.DataFrame(results)

    results_df.to_csv(OUTPUT_PATH, index=False)

    valid_correlations = results_df[
        "pearson_correlation"
    ].dropna()

    print("\nFRAME-LEVEL CORRELATION ANALYSIS COMPLETED")
    print(f"Valid measurements: {total_valid:,}")
    print(f"Frames analyzed: {len(results_df):,}")
    print(
        f"Frames with valid correlations: "
        f"{len(valid_correlations):,}"
    )

    if not valid_correlations.empty:

        print(
            f"Mean frame correlation: "
            f"{valid_correlations.mean():.6f}"
        )

        print(
            f"Median frame correlation: "
            f"{valid_correlations.median():.6f}"
        )

        print(
            f"Lowest frame correlation: "
            f"{valid_correlations.min():.6f}"
        )

        print(
            f"Highest frame correlation: "
            f"{valid_correlations.max():.6f}"
        )

    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
