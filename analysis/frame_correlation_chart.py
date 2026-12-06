
from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_PATH = (
    BASE_DIR / "outputs" / "tables"
    / "frame_correlation_summary.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs" / "static"

OUTPUT_PATH = OUTPUT_DIR / "frame_correlation_chart.png"


def main():

    print("FRAME CORRELATION CHART GENERATION STARTED")

    if not INPUT_PATH.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_PATH}"
        )

    df = pd.read_csv(INPUT_PATH)

    required_columns = {
        "frame_id",
        "measurements",
        "pearson_correlation"
    }

    if not required_columns.issubset(df.columns):
        raise ValueError(
            "Input CSV is missing required columns."
        )

    df = df.dropna(subset=["pearson_correlation"]).copy()

    if df.empty:
        raise ValueError("No valid correlations to plot.")

    # Sort frames by their original frame ID order.
    df = df.sort_values("frame_id").reset_index(drop=True)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(16, 7))

    ax.plot(
        range(len(df)),
        df["pearson_correlation"],
        marker="o",
        markersize=4,
        linewidth=1.5,
        label="Frame Pearson correlation"
    )

    ax.axhline(
        y=0,
        linestyle="--",
        linewidth=1,
        label="Zero correlation"
    )

    ax.axhline(
        y=df["pearson_correlation"].mean(),
        linestyle=":",
        linewidth=2,
        label=(
            f"Mean frame correlation: "
            f"{df['pearson_correlation'].mean():.4f}"
        )
    )

    ax.set_title(
        "Range and Raw Intensity Correlation Across LiDAR Frames",
        fontsize=14,
        fontweight="bold"
    )

    ax.set_xlabel("Frame Index")
    ax.set_ylabel("Pearson Correlation Coefficient")

    ax.set_ylim(-1, 1)

    ax.grid(True, alpha=0.3)
    ax.legend()

    plt.tight_layout()

    plt.savefig(
        OUTPUT_PATH,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("\nFRAME CORRELATION CHART GENERATED")
    print(f"Frames displayed: {len(df)}")
    print(
        f"Mean correlation: "
        f"{df['pearson_correlation'].mean():.6f}"
    )
    print(
        f"Lowest correlation: "
        f"{df['pearson_correlation'].min():.6f}"
    )
    print(
        f"Highest correlation: "
        f"{df['pearson_correlation'].max():.6f}"
    )
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
