
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from pathlib import Path

INPUT_PATH = "outputs/tables/range_intensity_summary.csv"
OUTPUT_PATH = "outputs/animations/lidar_intensity_decay.gif"

# Create output folder automatically
Path(OUTPUT_PATH).parent.mkdir(
    parents=True,
    exist_ok=True
)

# Load distance-based summary
df = pd.read_csv(INPUT_PATH)

# Extract distance midpoint from interval labels
df["distance_midpoint"] = (
    df["range_bin"]
    .str.extract(r"\[([0-9.]+),")
    .astype(float) + 0.5
)

df = df.dropna(subset=[
    "distance_midpoint",
    "mean_intensity"
])

# Set up animation
fig, ax = plt.subplots(figsize=(10, 6))

ax.set_xlim(0, 55)
ax.set_ylim(0, df["mean_intensity"].max() * 1.15)

ax.set_title("LiDAR Raw Intensity Across Measurement Distance")
ax.set_xlabel("Distance (meters)")
ax.set_ylabel("Average Raw Intensity")
ax.grid(True, alpha=0.3)

line, = ax.plot([], [], marker="o", linewidth=2)

def update(frame):

    current_data = df.iloc[:frame + 1]

    line.set_data(
        current_data["distance_midpoint"],
        current_data["mean_intensity"]
    )

    return line,

animation = FuncAnimation(
    fig,
    update,
    frames=len(df),
    interval=150,
    blit=True
)

# Save as GIF
animation.save(
    OUTPUT_PATH,
    writer=PillowWriter(fps=5)
)

plt.close(fig)

print("Animation 1 created successfully!")
print("Saved to:", OUTPUT_PATH)
