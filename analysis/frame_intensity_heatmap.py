
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

INPUT_PATH = "outputs/tables/frame_range_intensity_summary.csv"
OUTPUT_PATH = "outputs/static/frame_intensity_heatmap.png"

print("Generating frame intensity heatmap...\n")

# Load frame and distance summary
df = pd.read_csv(INPUT_PATH)

# Extract numeric distance-bin starting points
df["distance_bin"] = (
    df["range_bin"]
    .str.extract(r"\[(\d+),")[0]
    .astype(float)
)

# Create frame-by-distance matrix
heatmap_data = df.pivot_table(
    index="frame_id",
    columns="distance_bin",
    values="mean_intensity",
    aggfunc="mean"
)

# Sort frames and distance intervals
heatmap_data = heatmap_data.sort_index()
heatmap_data = heatmap_data.reindex(
    sorted(heatmap_data.columns),
    axis=1
)

# Create heatmap
fig, ax = plt.subplots(figsize=(16, 10))

image = ax.imshow(
    heatmap_data,
    aspect="auto",
    interpolation="nearest",
    cmap="YlOrRd"
)

# Titles and labels
ax.set_title(
    "LiDAR Intensity Across Frames and Distance Intervals",
    fontsize=15,
    fontweight="bold",
    pad=15
)

ax.set_xlabel("Distance Interval (meters)")
ax.set_ylabel("Frame ID")

# Display selected frame labels
tick_positions = list(range(0, len(heatmap_data), 10))

if len(heatmap_data) - 1 not in tick_positions:
    tick_positions.append(len(heatmap_data) - 1)

ax.set_yticks(tick_positions)
ax.set_yticklabels(
    heatmap_data.index[tick_positions],
    fontsize=8
)

# Display distance labels
ax.set_xticks(range(len(heatmap_data.columns)))
ax.set_xticklabels(
    [f"{int(value)}-{int(value) + 1}" for value in heatmap_data.columns],
    rotation=45,
    ha="right",
    fontsize=8
)

# Add color scale
colorbar = fig.colorbar(image, ax=ax)
colorbar.set_label("Mean Raw LiDAR Intensity")

plt.tight_layout()

# Save heatmap
Path(OUTPUT_PATH).parent.mkdir(
    parents=True,
    exist_ok=True
)

plt.savefig(
    OUTPUT_PATH,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("FRAME INTENSITY HEATMAP GENERATED!")
print("----------------------------------")
print(f"Frames analyzed: {heatmap_data.shape[0]}")
print(f"Distance intervals: {heatmap_data.shape[1]}")
print(f"Saved to: {OUTPUT_PATH}")
print("\nAnalysis complete!")
