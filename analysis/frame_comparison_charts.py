
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

INPUT_PATH = "outputs/tables/frame_comparison_summary.csv"
OUTPUT_PATH = "outputs/static/top_bottom_frame_intensity.png"

print("Generating top and bottom frame comparison chart...\n")

# Load frame comparison results
df = pd.read_csv(INPUT_PATH)

# Calculate the overall weighted average
overall_average = (
    (df["weighted_average_intensity"] * df["total_measurements"]).sum()
    / df["total_measurements"].sum()
)

# Select the top and bottom 10 frames
top_frames = df.nlargest(
    10, "weighted_average_intensity"
).sort_values("weighted_average_intensity")

bottom_frames = df.nsmallest(
    10, "weighted_average_intensity"
).sort_values("weighted_average_intensity")

# Create chart
fig, axes = plt.subplots(1, 2, figsize=(16, 8))

fig.suptitle(
    "Top 10 and Bottom 10 Frames by Weighted Average Intensity",
    fontsize=15,
    fontweight="bold"
)

# Top 10 frames
axes[0].barh(
    top_frames["frame_id"],
    top_frames["weighted_average_intensity"],
    color="#701C35"
)

axes[0].set_title("Top 10 Frames")
axes[0].set_xlabel("Weighted Average Intensity")
axes[0].axvline(
    overall_average,
    linestyle="--",
    color="gray",
    label=f"Overall Average: {overall_average:.2f}"
)
axes[0].legend(fontsize=8)

# Bottom 10 frames
axes[1].barh(
    bottom_frames["frame_id"],
    bottom_frames["weighted_average_intensity"],
    color="#A6A6A6"
)

axes[1].set_title("Bottom 10 Frames")
axes[1].set_xlabel("Weighted Average Intensity")
axes[1].axvline(
    overall_average,
    linestyle="--",
    color="gray",
    label=f"Overall Average: {overall_average:.2f}"
)
axes[1].legend(fontsize=8)

# Improve readability
for ax in axes:
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(axis="x", linestyle=":", alpha=0.4)
    ax.set_axisbelow(True)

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

print("FRAME COMPARISON CHART GENERATED!")
print("---------------------------------")
print(f"Overall weighted average: {overall_average:.2f}")
print(f"Top frames displayed: {len(top_frames)}")
print(f"Bottom frames displayed: {len(bottom_frames)}")
print(f"Saved to: {OUTPUT_PATH}")
