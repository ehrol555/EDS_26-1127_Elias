
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

INPUT_PATH = "outputs/tables/frame_comparison_summary.csv"
OUTPUT_PATH = "outputs/static/frame_intensity_trend.png"

print("Generating frame intensity trend chart...\n")

# Load frame comparison results
df = pd.read_csv(INPUT_PATH)

# Sort frames by their original frame ID order
df = df.sort_values("frame_id").reset_index(drop=True)

# Calculate overall weighted average
overall_average = (
    (df["weighted_average_intensity"] * df["total_measurements"]).sum()
    / df["total_measurements"].sum()
)

# Create line chart
plt.figure(figsize=(16, 7))

plt.plot(
    range(len(df)),
    df["weighted_average_intensity"],
    color="#701C35",
    linewidth=1.8,
    marker="o",
    markersize=3,
    label="Weighted Average Intensity"
)

# Add overall average reference line
plt.axhline(
    overall_average,
    color="gray",
    linestyle="--",
    linewidth=1.5,
    label=f"Overall Average: {overall_average:.2f}"
)

plt.title(
    "LiDAR Intensity Trend Across 107 Frames",
    fontsize=15,
    fontweight="bold"
)

plt.xlabel("Frame Sequence")
plt.ylabel("Weighted Average Intensity")

# Display selected frame labels to avoid overcrowding
tick_positions = list(range(0, len(df), 10))

if len(df) - 1 not in tick_positions:
    tick_positions.append(len(df) - 1)

plt.xticks(
    tick_positions,
    [df.iloc[i]["frame_id"] for i in tick_positions],
    rotation=45,
    ha="right",
    fontsize=8
)

plt.grid(axis="y", linestyle=":", alpha=0.4)
plt.legend()
plt.tight_layout()

# Save chart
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

print("FRAME INTENSITY TREND GENERATED!")
print("--------------------------------")
print(f"Frames analyzed: {df['frame_id'].nunique()}")
print(f"Overall weighted average: {overall_average:.2f}")
print(
    f"Highest frame intensity: "
    f"{df['weighted_average_intensity'].max():.2f}"
)
print(
    f"Lowest frame intensity: "
    f"{df['weighted_average_intensity'].min():.2f}"
)
print(f"Saved to: {OUTPUT_PATH}")
