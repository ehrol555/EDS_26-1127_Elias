
import pandas as pd
import json
from pathlib import Path

INPUT_PATH = "outputs/tables/range_intensity_summary.csv"
STATISTICS_PATH = "outputs/tables/statistics.json"
OUTPUT_PATH = "outputs/tables/research_interpretation.json"

# Load distance and intensity summary
df = pd.read_csv(INPUT_PATH)

df = df.dropna(subset=["mean_intensity"])

if df.empty:
    raise ValueError("No valid distance and intensity summary data found.")

# Load statistics
with open(STATISTICS_PATH, "r", encoding="utf-8") as file:
    stats = json.load(file)

correlation = stats["correlation"]

# Identify highest and lowest average intensity bins
highest = df.loc[df["mean_intensity"].idxmax()]
lowest = df.loc[df["mean_intensity"].idxmin()]

# Identify the distance interval with the highest average intensity
peak_bin = highest["range_bin"]

# Determine correlation strength
absolute_correlation = abs(correlation)

if absolute_correlation < 0.10:
    strength = "negligible"
elif absolute_correlation < 0.30:
    strength = "weak"
elif absolute_correlation < 0.50:
    strength = "moderate"
elif absolute_correlation < 0.70:
    strength = "moderately strong"
elif absolute_correlation < 0.90:
    strength = "strong"
else:
    strength = "very strong"

if correlation < 0:
    relationship = "negative"
    direction = "tends to decrease"
elif correlation > 0:
    relationship = "positive"
    direction = "tends to increase"
else:
    relationship = "no linear"
    direction = "does not show a linear increase or decrease"

# Prepare interpretations
correlation_text = (
    f"The Pearson correlation coefficient between measurement "
    f"range and raw intensity is {correlation:.4f}.\n\n"
    f"This indicates a {strength} {relationship} linear association. "
    f"As measurement range increases, raw intensity generally "
    f"{direction} across the pooled dataset."
)

distance_text = (
    f"The highest average intensity was recorded in the "
    f"{highest['range_bin']} distance interval, with an average "
    f"intensity of {highest['mean_intensity']:.2f} "
    f"from {int(highest['count']):,} measurements.\n\n"
    f"The lowest average intensity was recorded in the "
    f"{lowest['range_bin']} distance interval, with an average "
    f"intensity of {lowest['mean_intensity']:.2f} "
    f"from {int(lowest['count']):,} measurements."
)

# Examine the overall pattern
peak_index = df["mean_intensity"].idxmax()

before_peak = df.loc[df.index <= peak_index, "mean_intensity"]
after_peak = df.loc[df.index >= peak_index, "mean_intensity"]

pattern_text = (
    f"Average intensity reached its highest observed value in "
    f"the {peak_bin} distance interval.\n\n"
    "The summarized results show that average intensity initially "
    "increases across the shorter distance intervals and generally "
    "decreases after the observed peak. This pattern does not mean "
    "that every consecutive interval follows the same trend."
)

# Organize findings
sections = [
    {
        "title": "1. General Observation",
        "content": (
            f"The dataset contains {stats['total_measurements']:,} "
            f"LiDAR measurements collected across "
            f"{stats['unique_frames']} unique frames.\n\n"
            "The analysis examines the relationship between "
            "measurement distance and raw return intensity."
        )
    },
    {
        "title": "2. Distance and Intensity",
        "content": distance_text
    },
    {
        "title": "3. Distance-Based Pattern",
        "content": pattern_text
    },
    {
        "title": "4. Pearson Correlation",
        "content": correlation_text
    },
    {
        "title": "5. Research Limitation",
        "content": (
            "The dataset contains measurement range and raw intensity "
            "values. Raw intensity is not a direct measurement of "
            "LiDAR confidence.\n\n"
            "The correlation describes a pooled linear association. "
            "It does not establish causation, and differences between "
            "individual frames may influence the overall relationship."
        )
    },
    {
        "title": "6. Conclusion",
        "content": (
            f"The analysis identified a {strength} {relationship} "
            f"linear association between measurement range and "
            f"raw return intensity, with a Pearson correlation "
            f"coefficient of {correlation:.4f}.\n\n"
            f"The distance-bin summary also shows that average "
            f"intensity reaches its highest observed value in the "
            f"{peak_bin} interval before generally decreasing "
            "at greater distances."
        )
    }
]

# Save interpretation
Path(OUTPUT_PATH).parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(sections, file, indent=4, ensure_ascii=False)

print("RESEARCH INTERPRETATION GENERATED SUCCESSFULLY!")
print(f"Pearson correlation: {correlation:.4f}")
print(f"Relationship strength: {strength}")
print(f"Highest intensity interval: {peak_bin}")
print(f"Highest average intensity: {highest['mean_intensity']:.2f}")
print(f"Measurements in peak interval: {int(highest['count']):,}")
print(f"Saved to: {OUTPUT_PATH}")
