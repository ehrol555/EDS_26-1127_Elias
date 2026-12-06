
import pandas as pd
import numpy as np

FRAME_INPUT = "outputs/tables/frame_range_intensity_summary.csv"
COMPARISON_INPUT = "outputs/tables/frame_comparison_summary.csv"

EXPECTED_FRAMES = 107
EXPECTED_MEASUREMENTS_PER_FRAME = 172800

print("VALIDATING FRAME COMPARISON RESULTS...\n")

# Load source and comparison datasets
source = pd.read_csv(FRAME_INPUT)
comparison = pd.read_csv(COMPARISON_INPUT)

# Validation 1: Number of frames
source_frames = source["frame_id"].nunique()
comparison_frames = comparison["frame_id"].nunique()

print("1. FRAME COUNT")
print(f"Source frames: {source_frames}")
print(f"Comparison frames: {comparison_frames}")

assert source_frames == EXPECTED_FRAMES
assert comparison_frames == EXPECTED_FRAMES

print("PASS: All 107 frames are included.\n")

# Validation 2: Measurement totals
source_totals = source.groupby("frame_id")["count"].sum()

comparison_totals = comparison.set_index(
    "frame_id"
)["total_measurements"]

totals_match = source_totals.sort_index().equals(
    comparison_totals.sort_index()
)

print("2. MEASUREMENT TOTALS")
print(f"Expected measurements per frame: {EXPECTED_MEASUREMENTS_PER_FRAME}")
print(f"Minimum measurements: {source_totals.min()}")
print(f"Maximum measurements: {source_totals.max()}")

assert totals_match
assert (
    source_totals == EXPECTED_MEASUREMENTS_PER_FRAME
).all()

print("PASS: Measurement totals match.\n")

# Validation 3: Independently recalculate weighted averages
source["weighted_sum"] = (
    source["mean_intensity"] * source["count"]
)

independent = source.groupby("frame_id").agg(
    total_count=("count", "sum"),
    weighted_sum=("weighted_sum", "sum")
)

independent["weighted_average"] = (
    independent["weighted_sum"] /
    independent["total_count"]
)

comparison_indexed = comparison.set_index("frame_id")

differences = (
    independent["weighted_average"].sort_index()
    - comparison_indexed["weighted_average_intensity"].sort_index()
).abs()

max_difference = differences.max()

print("3. WEIGHTED AVERAGE VALIDATION")
print(f"Maximum calculation difference: {max_difference:.12f}")

assert np.allclose(
    independent["weighted_average"].sort_index(),
    comparison_indexed["weighted_average_intensity"].sort_index(),
    rtol=1e-10,
    atol=1e-10
)

print("PASS: All weighted averages match.\n")

# Validation 4: Overall weighted average
overall_weighted = (
    independent["weighted_sum"].sum() /
    independent["total_count"].sum()
)

saved_overall = (
    comparison["weighted_average_intensity"]
    * comparison["total_measurements"]
).sum() / comparison["total_measurements"].sum()

print("4. OVERALL WEIGHTED AVERAGE")
print(f"Independent result: {overall_weighted:.6f}")
print(f"Comparison result: {saved_overall:.6f}")

assert np.isclose(
    overall_weighted,
    saved_overall,
    rtol=1e-10,
    atol=1e-10
)

print("PASS: Overall weighted average matches.\n")

print("=" * 45)
print("ALL FRAME COMPARISON VALIDATIONS PASSED!")
print("=" * 45)
