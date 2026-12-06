
import zipfile
import io
import tifffile
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from pathlib import Path

ZIP_PATH = "ABL_Dataset_sample.zip"
OUTPUT_PATH = "outputs/animations/lidar_frames.gif"

Path(OUTPUT_PATH).parent.mkdir(parents=True, exist_ok=True)

# Find all LiDAR intensity images inside the ZIP file
with zipfile.ZipFile(ZIP_PATH, "r") as archive:
    files = sorted([
        name for name in archive.namelist()
        if "img_intensity16" in name and name.lower().endswith(".tif")
    ])

    if not files:
        raise FileNotFoundError("No LiDAR intensity TIFF images found.")

    # Load the first image to determine its dimensions
    first_image = tifffile.imread(
        io.BytesIO(archive.read(files[0]))
    )

    fig, ax = plt.subplots(figsize=(8, 6))
    image_plot = ax.imshow(first_image, cmap="inferno", vmin=0, vmax=10000)
    title = ax.set_title("LiDAR Intensity - Frame 1")
    ax.set_xlabel("Pixel position (X)")
    ax.set_ylabel("Pixel position (Y)")
    fig.colorbar(image_plot, ax=ax, label="Raw intensity")

    def update(frame):
        with zipfile.ZipFile(ZIP_PATH, "r") as current_archive:
            image_data = tifffile.imread(
                io.BytesIO(current_archive.read(files[frame]))
            )

        image_plot.set_data(image_data)
        title.set_text(f"LiDAR Intensity - Frame {frame + 1} of {len(files)}")
        return image_plot, title

    animation = FuncAnimation(
        fig,
        update,
        frames=len(files),
        interval=150,
        blit=False
    )

    animation.save(OUTPUT_PATH, writer=PillowWriter(fps=5))

    plt.close(fig)

print("Animation 2 created successfully!")
print("Total frames:", len(files))
print("Saved to:", OUTPUT_PATH)
