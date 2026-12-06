
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import numpy as np

# Create output directory
OUTPUT_FOLDER = Path("outputs/static")
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

# ==========================================
# GRAPH 1: RANGE VS AVERAGE INTENSITY
# ==========================================

INPUT_PATH = "outputs/tables/range_intensity_summary.csv"
OUTPUT_PATH = OUTPUT_FOLDER / "range_vs_intensity.png"

df = pd.read_csv(INPUT_PATH)

df["distance_midpoint"] = (
    df["range_bin"].str.extract(r"\[([0-9.]+),").astype(float) + 0.5
)

plt.figure(figsize=(12, 6))
plt.plot(
    df["distance_midpoint"],
    df["mean_intensity"],
    marker="o",
    linewidth=2
)

plt.title("Average LiDAR Raw Intensity Across Distance Intervals")
plt.xlabel("Distance (meters)")
plt.ylabel("Average Raw Intensity")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUTPUT_PATH, dpi=300)
plt.close()

# ==========================================
# GRAPH 2: RANGE VS INTENSITY SCATTER PLOT
# ==========================================

INPUT_DATA = "data/processed/lidar_dataset.csv"

sample = pd.read_csv(
    INPUT_DATA,
    usecols=["range_m", "intensity_raw_16bit"]
).sample(n=20000, random_state=42)

plt.figure(figsize=(12, 6))
plt.scatter(
    sample["range_m"],
    sample["intensity_raw_16bit"],
    alpha=0.3,
    s=8
)

plt.title("LiDAR Range vs Raw Intensity")
plt.xlabel("Distance (meters)")
plt.ylabel("Raw Intensity")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUTPUT_FOLDER / "range_intensity_scatter.png", dpi=300)
plt.close()

# ==========================================
# GRAPH 3: RAW INTENSITY DISTRIBUTION
# ==========================================

sample = pd.read_csv(
    INPUT_DATA,
    usecols=["intensity_raw_16bit"]
).sample(n=100000, random_state=42)

plt.figure(figsize=(12, 6))
plt.hist(
    sample["intensity_raw_16bit"],
    bins=50,
    edgecolor="black"
)

plt.title("Distribution of LiDAR Raw Intensity")
plt.xlabel("Raw Intensity")
plt.ylabel("Frequency")
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig(OUTPUT_FOLDER / "intensity_distribution.png", dpi=300)
plt.close()

# ==========================================
# GRAPH 4: FRAME-BASED INTENSITY COMPARISON
# ==========================================

FRAME_INPUT = "outputs/tables/frame_range_intensity_summary.csv"
FRAME_OUTPUT = OUTPUT_FOLDER / "frame_intensity_comparison.png"

frame_df = pd.read_csv(FRAME_INPUT)

# Select up to five frames for a readable comparison
available_frames = sorted(frame_df["frame_id"].unique())
selected_frames = available_frames[:5]

frame_df = frame_df[
    frame_df["frame_id"].isin(selected_frames)
].copy()

# Extract distance interval midpoint
frame_df["distance_midpoint"] = (
    frame_df["range_bin"].astype(str)
    .str.extract(r"\[([0-9.]+),")[0]
    .astype(float) + 0.5
)

plt.figure(figsize=(12, 6))

for frame_id in selected_frames:
    current = frame_df[
        frame_df["frame_id"] == frame_id
    ].sort_values("distance_midpoint")

    plt.plot(
        current["distance_midpoint"],
        current["mean_intensity"],
        marker="o",
        linewidth=1.8,
        label=f"Frame {frame_id}"
    )

plt.title("Average Raw Intensity Across Distance by Frame")
plt.xlabel("Distance (meters)")
plt.ylabel("Average Raw Intensity")
plt.legend(title="LiDAR Frames")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(FRAME_OUTPUT, dpi=300)
plt.close()

print("All visualizations generated successfully.")
print("Output folder:", OUTPUT_FOLDER)
