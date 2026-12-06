
import json
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    BASE_DIR / "data" / "processed" / "lidar_dataset.csv"
)

SUMMARY_PATH = (
    BASE_DIR / "outputs" / "tables"
    / "frame_correlation_summary.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "outputs" / "tables"
    / "frame_correlation_validation.json"
)

EXPECTED_FRAMES = 107
EXPECTED_MEASUREMENTS_PER_FRAME = 172_800
CHUNK_SIZE = 100_000


def main():

    print("FRAME CORRELATION VALIDATION STARTED")

    if not DATASET_PATH.exists() or DATASET_PATH.stat().st_size == 0:
        raise FileNotFoundError(
            f"Dataset missing or empty: {DATASET_PATH}"
        )

    if not SUMMARY_PATH.exists():
        raise FileNotFoundError(
            f"Frame correlation summary missing: {SUMMARY_PATH}"
        )

    summary = pd.read_csv(SUMMARY_PATH)

    required_columns = {
        "frame_id",
        "measurements",
        "pearson_correlation"
    }

    if not required_columns.issubset(summary.columns):
        raise ValueError(
            "Frame correlation summary has missing columns."
        )

    if summary["frame_id"].duplicated().any():
        raise ValueError("Duplicate frame IDs found in summary.")

    frame_stats = {}
    total_valid = 0

    columns = [
        "frame_id",
        "range_m",
        "intensity_raw_16bit"
    ]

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

            values = {
                "count": count,
                "mean_x": mean_x,
                "mean_y": mean_y,
                "m2_x": np.sum(centered_x ** 2),
                "m2_y": np.sum(centered_y ** 2),
                "cross": np.sum(centered_x * centered_y)
            }

            key = str(frame_id)

            if key not in frame_stats:
                frame_stats[key] = values
            else:
                old = frame_stats[key]
                old_count = old["count"]
                combined = old_count + count

                dx = mean_x - old["mean_x"]
                dy = mean_y - old["mean_y"]

                old["m2_x"] += (
                    values["m2_x"]
                    + dx**2 * old_count * count / combined
                )

                old["m2_y"] += (
                    values["m2_y"]
                    + dy**2 * old_count * count / combined
                )

                old["cross"] += (
                    values["cross"]
                    + dx * dy * old_count * count / combined
                )

                old["mean_x"] += dx * count / combined
                old["mean_y"] += dy * count / combined
                old["count"] = combined

    independent = {}

    for frame_id, stats in frame_stats.items():

        if stats["m2_x"] <= 0 or stats["m2_y"] <= 0:
            correlation = None
        else:
            correlation = (
                stats["cross"]
                / np.sqrt(stats["m2_x"] * stats["m2_y"])
            )

        independent[frame_id] = {
            "measurements": stats["count"],
            "pearson_correlation": correlation
        }

    summary_ids = set(summary["frame_id"].astype(str))
    independent_ids = set(independent)

    missing_frames = sorted(independent_ids - summary_ids)
    extra_frames = sorted(summary_ids - independent_ids)

    count_matches = True
    correlation_matches = True
    max_difference = 0.0

    for row in summary.itertuples(index=False):

        frame_id = str(row.frame_id)

        if frame_id not in independent:
            count_matches = False
            correlation_matches = False
            continue

        expected = independent[frame_id]

        if int(row.measurements) != expected["measurements"]:
            count_matches = False

        original_corr = row.pearson_correlation
        independent_corr = expected["pearson_correlation"]

        if pd.isna(original_corr) and independent_corr is None:
            continue

        if pd.isna(original_corr) or independent_corr is None:
            correlation_matches = False
            continue

        difference = abs(
            float(original_corr) - independent_corr
        )

        max_difference = max(max_difference, difference)

        if not np.isclose(
            float(original_corr),
            independent_corr,
            rtol=1e-10,
            atol=1e-12
        ):
            correlation_matches = False

    frame_count_matches = (
        len(independent) == EXPECTED_FRAMES
        and len(summary) == EXPECTED_FRAMES
        and not missing_frames
        and not extra_frames
    )

    measurement_counts_match = all(
        stats["measurements"] == EXPECTED_MEASUREMENTS_PER_FRAME
        for stats in independent.values()
    )

    results = {
        "dataset": DATASET_PATH.name,
        "total_valid_measurements": int(total_valid),
        "expected_frames": EXPECTED_FRAMES,
        "independently_analyzed_frames": len(independent),
        "summary_frames": len(summary),
        "frame_count_matches": bool(frame_count_matches),
        "measurement_counts_match": bool(measurement_counts_match),
        "correlation_matches": bool(correlation_matches),
        "maximum_absolute_correlation_difference": float(max_difference),
        "missing_frames": missing_frames,
        "extra_frames": extra_frames,
        "validation_passed": bool(
            frame_count_matches
            and measurement_counts_match
            and count_matches
            and correlation_matches
        )
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("\nFRAME CORRELATION VALIDATION COMPLETED")
    print(f"Valid measurements: {total_valid:,}")
    print(f"Frames independently analyzed: {len(independent)}")
    print(f"Frame count matches: {frame_count_matches}")
    print(f"Measurements per frame match: {measurement_counts_match}")
    print(f"Measurement counts match summary: {count_matches}")
    print(f"Correlations match: {correlation_matches}")
    print(
        "Maximum absolute correlation difference: "
        f"{max_difference:.15g}"
    )
    print(f"Validation passed: {results['validation_passed']}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
