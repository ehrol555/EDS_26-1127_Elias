# LiDAR Research System

**Topic ID:** AUT-01  
**Student Number:** TUPM-26-1127  
**Author:** Elias, Ehrol Deen D.

## 1. Project Overview

The LiDAR Research System is a web-based research application developed using Python and Flask. It analyzes the relationship between LiDAR measurement range and raw return intensity through data cleaning, statistical analysis, frame comparisons, and data visualization.

## 2. Dataset Information

| Item | Description |
|---|---|
| Original dataset name | [INSERT DATASET NAME] |
| Dataset provider | [INSERT PROVIDER] |
| Dataset URL | [INSERT SOURCE URL] |
| Dataset license | [INSERT LICENSE] |
| Processed dataset | `data/processed/lidar_dataset.csv` |
| Total measurements | 18,489,600 |
| Total frames | 107 |

### Dataset Variables

- `frame_id` – Identifies the LiDAR frame.
- `range_m` – Measurement distance in meters.
- `intensity_raw_16bit` – Recorded raw LiDAR return intensity.

Other original dataset columns may be retained where applicable.

### Unique Filter

The duplicate-record check uses the combined fields:

- `frame_id`
- `range_m`
- `intensity_raw_16bit`

Distance-based analysis groups measurements into one-meter intervals. The duplicate count is based on this selected combination of fields, not necessarily identical complete records.

### Dataset Acquisition and Redistribution

Dataset redistribution must follow the original provider's license.

If redistribution is prohibited, the repository should contain permitted sample data and instructions explaining:
1. Where to obtain the original dataset.
2. Any required account or access procedure.
3. Which dataset files or subsets to download.
4. How to place the files in the project.
5. How to generate the processed dataset.

## 3. Features and Activity 10 Foundation

### Components Retained from Activity 10

- Flask application foundation and routing.
- User registration and authentication.
- Account models using SQLAlchemy.
- Validated forms.
- SQLite database integration.
- Shared HTML templates.

### New Features

- Research dashboard.
- Dataset information page.
- Data cleaning and validation reports.
- Descriptive statistical analysis.
- Range and intensity analysis.
- Pearson correlation analysis.
- Frame-level comparisons.
- Research interpretation.
- Static data visualizations.
- Animated LiDAR visualizations.
- Exported numerical results and tables.

## 4. Environment and Dependencies

### Requirements

- Python 3.10 or compatible version.
- pip package manager.
- Modern web browser.
- Sufficient memory and storage for the dataset.

### Installation

Clone the repository:

```bash
git clone https://github.com/ehrol555/EDS_26-1127_Elias.git
cd EDS_26-1127_Elias
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 5. Secret-Key Configuration

The application uses Flask's secret key for session security.

Set a private secret key through an environment variable.

Windows PowerShell:

```powershell
$env:SECRET_KEY="your-private-random-secret"
```

macOS/Linux:

```bash
export SECRET_KEY="your-private-random-secret"
```

Never publish actual secret values, passwords, or `.env` files in the GitHub repository.

The development fallback in `config.py` is intended only for local development.

## 6. Database Initialization

The application uses SQLite and SQLAlchemy.

If the database tables have not yet been created, initialize them using the project's database object.

For a project that exposes `db` from `models.py`:

```bash
flask --app app shell
```

Then:

```python
from models import db
db.create_all()
```

Exit the shell:

```python
exit()
```

The database will be created at the configured SQLite location.

Do not distribute private account records or an existing database containing real user information.

## 7. Application Launch

From the project root directory, run:

```bash
python app.py
```

Open the application:

```text
http://127.0.0.1:5000/
```

Keep the terminal running while using the application.

## 8. Account Registration and Login

1. Open the application in a browser.
2. Navigate to the registration page.
3. Enter the required registration details.
4. Create a new account.
5. Log in using the newly registered account.
6. Navigate through the available research pages.

Evaluators can create their own accounts locally. No private account credentials are included in the submission.

## 9. Regenerating Research Analysis

Analysis scripts are located in the `analysis/` directory.

Run the scripts from the project root directory.

Descriptive statistics:

```bash
python analysis/statistics.py
```

Range and intensity analysis:

```bash
python analysis/range_intensity_bins.py
```

Research interpretation:

```bash
python analysis/interpretation.py
```

Frame comparison:

```bash
python analysis/frame_comparison.py
```

Other validation and visualization scripts are also available in the `analysis/` directory.

Ensure the required dataset is available before running the scripts. Run dependent scripts in the appropriate order.

Generated numerical results and visualizations are saved under `outputs/`.

## 10. Visualization Playback

### Static Visualizations

Location:

```text
outputs/static/
```

The application includes graphs such as:

- Range versus intensity.
- Range-intensity scatter plot.
- Intensity distribution.
- Frame intensity comparison.
- Top and bottom frame intensity.
- Frame intensity trend.
- Frame intensity heatmap.
- Frame-level correlation chart.

### Animated Visualizations

Location:

```text
outputs/animations/
```

The application includes:

- LiDAR intensity decay animation.
- LiDAR frame animation.

Open the Research Results or relevant visualization pages in the application to view the graphs and play the animations.

## 11. Research Findings

The processed dataset contains 18,489,600 measurements across 107 frames.

The calculated Pearson correlation between range and raw intensity is approximately **-0.5458**, indicating a moderately strong negative linear association.

The highest average intensity occurs in the 3–4 meter distance interval, with an average of approximately 1,912.94.

These results describe statistical associations and do not establish causation. Raw intensity is not a direct measurement of LiDAR confidence.

## 12. Known Limitations

- Analysis depends on the availability and quality of the dataset.
- The overall correlation combines measurements from 107 frames.
- Surface characteristics and sensor conditions may affect intensity.
- Statistical outliers are not automatically invalid measurements.
- Duplicate checks use selected key fields rather than every original dataset field.
- Processing the full dataset may require substantial memory and storage.
- Dataset redistribution is subject to the original license.
- Results should be interpreted within the limitations of the available measurements and research design.

## 13. Repository Information

**Repository Name:** `EDS_26-1127_Elias`

**GitHub URL:** [INSERT PUBLIC REPOSITORY URL]

The repository should include the Flask application, analysis modules, templates, static resources, permitted data, exported outputs, dependency list, and documentation.

The `.gitignore` file must exclude:
- Virtual environments.
- Private databases and account records.
- Secret keys and `.env` files.
- Python cache files.
- Unnecessary temporary files.
