import os
import json
import logging

from io import BytesIO
from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    request,
    flash,
    send_from_directory,
    send_file
)

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from flask_login import (
    LoginManager,
    login_user,
    login_required,
    logout_user
)

from flask_wtf.csrf import CSRFProtect

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from config import Config
from models import db, User, Student, Inquiry
from forms import ContactForm, LoginForm, RegisterForm



# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app = Flask(
    __name__,
    instance_relative_config=True
)

app.config.from_object(Config)
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=[]
)

app.static_folder = "static"

# Enable application-wide CSRF protection
csrf = CSRFProtect(app)

@app.context_processor
def inject_csrf_token():
    from flask_wtf.csrf import generate_csrf
    return {"csrf_token": generate_csrf}



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OUTPUT_DIR = Path("outputs")
TABLE_DIR = OUTPUT_DIR / "tables"
DATASET_PATH = Path("data/processed/lidar_dataset.csv")


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

db.init_app(app)

# Flask-Login configuration
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.session_protection = "strong"


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (ValueError, TypeError):
        return None



# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def load_json_file(file_path):
    """Safely load a JSON file."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required file not found: {file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_csv_file(file_path):
    """Check and load a CSV file."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required file not found: {file_path}"
        )

    return pd.read_csv(file_path)


# --------------------------------------------------
# GENERATED OUTPUT FILES
# --------------------------------------------------


PUBLIC_OUTPUT_DIRS = {
    "static",
    "animations"
}

ALLOWED_OUTPUT_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp"
}


@app.route("/outputs/<path:filename>")
def serve_output(filename):
    requested_path = Path(filename)

    # Only allow approved public output folders.
    if (
        not requested_path.parts
        or requested_path.parts[0] not in PUBLIC_OUTPUT_DIRS
        or len(requested_path.parts) < 2
    ):
        return {"error": "File not found."}, 404

    # Only allow image and animation files.
    if requested_path.suffix.lower() not in ALLOWED_OUTPUT_EXTENSIONS:
        return {"error": "File not found."}, 404

    return send_from_directory(
        str(OUTPUT_DIR),
        requested_path.as_posix()
    )



# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("home.html")


# --------------------------------------------------
# RESEARCH RESULTS PAGE
# --------------------------------------------------

@app.route("/results")
def results():

    frame_file = (
        TABLE_DIR / "frame_range_intensity_summary.csv"
    )

    available_frames = []

    try:
        if frame_file.exists():

            frame_df = pd.read_csv(
                frame_file,
                usecols=["frame_id"]
            )

            available_frames = sorted(
                frame_df["frame_id"]
                .dropna()
                .unique()
                .tolist()
            )

    except (OSError, ValueError, pd.errors.ParserError):
        logger.exception("Unable to load available frames.")
        flash("Unable to load the frame list.")

    selected_frame = request.args.get(
        "frame_id",
        ""
    )

    if selected_frame not in available_frames:
        selected_frame = ""

    return render_template(
        "results.html",
        available_frames=available_frames,
        selected_frame=selected_frame
    )


# --------------------------------------------------
# FRAME COMPARISON CHART
# --------------------------------------------------

@app.route("/results/frame-chart/<path:frame_id>")
def frame_chart(frame_id):

    csv_path = (
        TABLE_DIR / "frame_range_intensity_summary.csv"
    )

    if not csv_path.exists():
        flash("Frame summary file was not found.")
        return redirect(url_for("results"))

    try:
        df = pd.read_csv(csv_path)

        required_columns = {
            "frame_id",
            "range_bin",
            "mean_intensity"
        }

        if not required_columns.issubset(df.columns):
            flash("Frame summary file has an invalid format.")
            return redirect(url_for("results"))

        frame_data = df[
            df["frame_id"] == frame_id
        ].copy()

        if frame_data.empty:
            flash("Selected frame was not found.")
            return redirect(url_for("results"))

        bounds = frame_data["range_bin"].str.extract(
            r"\[\s*([\d.]+)\s*,\s*([\d.]+)"
        )

        frame_data["distance_midpoint"] = (
            bounds.astype(float).mean(axis=1)
        )

        frame_data["mean_intensity"] = pd.to_numeric(
            frame_data["mean_intensity"],
            errors="coerce"
        )

        frame_data = frame_data.dropna(
            subset=[
                "distance_midpoint",
                "mean_intensity"
            ]
        )

        if frame_data.empty:
            flash("No valid measurements are available for this frame.")
            return redirect(url_for("results"))

        frame_data = frame_data.sort_values(
            "distance_midpoint"
        )

        fig, ax = plt.subplots(figsize=(10, 5))

        try:
            ax.plot(
                frame_data["distance_midpoint"],
                frame_data["mean_intensity"],
                marker="o",
                linewidth=2
            )

            ax.set_title(
                f"LiDAR Intensity by Distance - {frame_id}"
            )

            ax.set_xlabel(
                "Measurement Distance (meters)"
            )

            ax.set_ylabel(
                "Average Raw Intensity"
            )

            ax.grid(
                True,
                alpha=0.3
            )

            fig.tight_layout()

            image_buffer = BytesIO()

            fig.savefig(
                image_buffer,
                format="png",
                dpi=150
            )

            image_buffer.seek(0)

            return send_file(
                image_buffer,
                mimetype="image/png",
                download_name="frame_intensity.png"
            )

        finally:
            plt.close(fig)

    except (OSError, ValueError, KeyError, TypeError,
            pd.errors.ParserError):

        logger.exception("Frame chart generation failed.")

        flash("Unable to generate the selected frame chart.")
        return redirect(url_for("results"))


# --------------------------------------------------
# FRAME STATISTICS
# --------------------------------------------------

@app.route("/results/frame-stats/<path:frame_id>")
def frame_stats(frame_id):

    csv_path = (
        TABLE_DIR / "frame_range_intensity_summary.csv"
    )

    if not csv_path.exists():
        return {"error": "Frame summary file was not found."}, 404

    try:
        df = pd.read_csv(csv_path)

        required_columns = {
            "frame_id",
            "range_bin",
            "count",
            "mean_intensity"
        }

        if not required_columns.issubset(df.columns):
            return {"error": "Invalid frame summary format."}, 500

        frame_data = df[
            df["frame_id"] == frame_id
        ].copy()

        if frame_data.empty:
            return {"error": "Selected frame was not found."}, 404

        bounds = frame_data["range_bin"].str.extract(
            r"\[\s*([\d.]+)\s*,\s*([\d.]+)"
        )

        frame_data["distance_midpoint"] = (
            bounds.astype(float).mean(axis=1)
        )

        frame_data["count"] = pd.to_numeric(
            frame_data["count"],
            errors="coerce"
        )

        frame_data["mean_intensity"] = pd.to_numeric(
            frame_data["mean_intensity"],
            errors="coerce"
        )

        frame_data = frame_data.dropna(
            subset=[
                "distance_midpoint",
                "count",
                "mean_intensity"
            ]
        )

        total_measurements = int(
            frame_data["count"].sum()
        )

        if total_measurements > 0:

            average_intensity = (
                frame_data["mean_intensity"] *
                frame_data["count"]
            ).sum() / total_measurements

            average_distance = (
                frame_data["distance_midpoint"] *
                frame_data["count"]
            ).sum() / total_measurements

        else:
            average_intensity = 0
            average_distance = 0

        if frame_data.empty:
            highest_intensity = 0
            lowest_intensity = 0
        else:
            highest_intensity = (
                frame_data["mean_intensity"].max()
            )

            lowest_intensity = (
                frame_data["mean_intensity"].min()
            )

        return {
            "frame_id": frame_id,
            "total_measurements": total_measurements,
            "average_intensity": round(
                float(average_intensity), 2
            ),
            "highest_intensity": round(
                float(highest_intensity), 2
            ),
            "lowest_intensity": round(
                float(lowest_intensity), 2
            ),
            "average_distance": round(
                float(average_distance), 2
            )
        }

    except (OSError, ValueError, KeyError, TypeError,
            pd.errors.ParserError):

        logger.exception("Frame statistics calculation failed.")

        return {
            "error": "Unable to calculate frame statistics."
        }, 500


# --------------------------------------------------
# RESEARCH INTERPRETATION
# --------------------------------------------------

@app.route("/interpretation")
@login_required
def interpretation():

    file_path = (
        TABLE_DIR / "research_interpretation.json"
    )

    try:
        sections = load_json_file(file_path)

    except FileNotFoundError:
        flash("Research interpretation file was not found.")
        return redirect(url_for("dashboard"))

    except (json.JSONDecodeError, OSError):
        logger.exception("Research interpretation loading failed.")

        flash("Unable to load the research interpretation.")
        return redirect(url_for("dashboard"))

    return render_template(
        "interpretation.html",
        sections=sections
    )


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    stats_path = TABLE_DIR / "statistics.json"
    quality_path = TABLE_DIR / "data_quality.json"

    try:
        stats = load_json_file(stats_path)
        quality = load_json_file(quality_path)

    except FileNotFoundError:
        flash("A required dashboard report was not found.")
        return redirect(url_for("home"))

    except (json.JSONDecodeError, OSError):
        logger.exception("Dashboard report loading failed.")

        flash("Unable to load dashboard reports.")
        return redirect(url_for("home"))

    return render_template(
        "dashboard.html",
        stats=stats,
        quality=quality
    )


# --------------------------------------------------
# DATA CLEANING REPORT
# --------------------------------------------------

@app.route("/data-cleaning")
@login_required
def data_cleaning():

    quality_path = TABLE_DIR / "data_quality.json"

    try:
        quality = load_json_file(quality_path)

    except FileNotFoundError:
        flash("Data quality report was not found.")
        return redirect(url_for("dashboard"))

    except (json.JSONDecodeError, OSError):
        logger.exception("Data quality report loading failed.")

        flash("Unable to load the data quality report.")
        return redirect(url_for("dashboard"))

    return render_template(
        "data_cleaning.html",
        quality=quality
    )


# --------------------------------------------------
# DATASET PAGE
# --------------------------------------------------

@app.route("/dataset")
@login_required
def dataset():

    quality_path = TABLE_DIR / "data_quality.json"

    try:
        quality = load_json_file(quality_path)

    except FileNotFoundError:
        flash("Data quality report was not found.")
        return redirect(url_for("dashboard"))

    except (json.JSONDecodeError, OSError):
        logger.exception("Data quality report loading failed.")

        flash("Unable to load the data quality report.")
        return redirect(url_for("dashboard"))

    if not DATASET_PATH.exists():
        flash("Processed LiDAR dataset was not found.")
        return redirect(url_for("dashboard"))

    min_range_input = request.args.get("min_range", "0")
    max_range_input = request.args.get("max_range", "53.549")

    selected_frame = request.args.get(
        "frame_id",
        ""
    )

    try:
        min_range = float(min_range_input)
        max_range = float(max_range_input)

        if (
            not pd.notna(min_range) or
            not pd.notna(max_range) or
            min_range < 0 or
            max_range < min_range
        ):
            raise ValueError

    except (ValueError, TypeError):
        flash("Please enter a valid range.")
        return redirect(url_for("dataset"))

    filtered_rows = []
    filtered_count = 0
    available_frames = set()

    try:
        for chunk in pd.read_csv(
            DATASET_PATH,
            usecols=[
                "frame_id",
                "range_m",
                "intensity_raw_16bit"
            ],
            chunksize=100_000
        ):

            available_frames.update(
                chunk["frame_id"].dropna().unique()
            )

            filtered = chunk[
                (chunk["range_m"] >= min_range) &
                (chunk["range_m"] <= max_range)
            ]

            if selected_frame:
                filtered = filtered[
                    filtered["frame_id"] == selected_frame
                ]

            filtered_count += len(filtered)

            if len(filtered_rows) < 10:

                remaining = 10 - len(filtered_rows)

                filtered_rows.extend(
                    filtered.head(remaining).values.tolist()
                )

    except (OSError, ValueError, KeyError,
            pd.errors.ParserError):

        logger.exception("Dataset loading failed.")

        flash("Unable to load or process the dataset.")
        return redirect(url_for("dashboard"))

    columns = [
        "frame_id",
        "range_m",
        "intensity_raw_16bit"
    ]

    return render_template(
        "dataset.html",
        columns=columns,
        rows=filtered_rows,
        quality=quality,
        min_range=min_range,
        max_range=max_range,
        filtered_count=filtered_count,
        available_frames=sorted(available_frames),
        selected_frame=selected_frame
    )


# --------------------------------------------------
# ABOUT PAGE
# --------------------------------------------------

@app.route("/about")
def about():
    return render_template("about.html")


# --------------------------------------------------
# CONTACT PAGE
# --------------------------------------------------

@app.route("/contact", methods=["GET", "POST"])
def contact():

    form = ContactForm()

    if form.validate_on_submit():

        try:
            inquiry = Inquiry(
                full_name=form.full_name.data.strip(),
                email=form.email.data.strip(),
                subject=form.subject.data.strip(),
                message=form.message.data.strip()
            )

            db.session.add(inquiry)
            db.session.commit()

            flash(
                "Your inquiry has been submitted successfully!",
                "success"
            )

            return redirect(url_for("contact"))

        except Exception:
            db.session.rollback()
            logger.exception("Inquiry submission failed.")

            flash(
                "Unable to submit your inquiry. Please try again."
            )

    return render_template(
        "contact.html",
        form=form
    )




# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    form = RegisterForm()

    if form.validate_on_submit():

        password = form.password.data

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return render_template("register.html", form=form)

        try:
            email = form.email.data.strip()

            existing_user = User.query.filter_by(email=email).first()

            if existing_user:
                flash("An account with this email already exists.")
                return render_template("register.html", form=form)

            hashed_pw = generate_password_hash(password)

            user = User(
                email=email,
                password=hashed_pw
            )

            db.session.add(user)
            db.session.commit()

            flash("Registration successful!")
            return redirect(url_for("login"))

        except Exception:
            db.session.rollback()
            logger.exception("User registration failed.")
            flash("Unable to complete registration. Please try again.")

    return render_template("register.html", form=form)

# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():

    form = LoginForm()

    if form.validate_on_submit():

        user = User.query.filter_by(
            email=form.email.data.strip()
        ).first()

        if user and check_password_hash(
            user.password,
            form.password.data
        ):

            login_user(user)

            flash("Logged in successfully.")

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template(
        "login.html",
        form=form
    )


# --------------------------------------------------
# USER LOGOUT
# --------------------------------------------------

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have been logged out.")

    return redirect(url_for("home"))


# --------------------------------------------------
# STUDENT MANAGEMENT
# --------------------------------------------------

@app.route("/students")
@login_required
def students():

    student_list = Student.query.all()

    return render_template(
        "students.html",
        students=student_list
    )


# ADD STUDENT
@app.route("/add-student", methods=["POST"])
@login_required
def add_student():

    name = request.form.get(
        "name",
        ""
    ).strip()

    email = request.form.get(
        "email",
        ""
    ).strip()

    if not name or not email:
        flash("Please provide both name and email.")
        return redirect(url_for("students"))

    try:
        student = Student(
            full_name=name,
            email=email
        )

        db.session.add(student)
        db.session.commit()

        flash("Student added successfully.")

    except Exception:
        db.session.rollback()

        logger.exception("Student addition failed.")

        flash("Unable to add student. Please try again.")

    return redirect(url_for("students"))


# DELETE STUDENT
@app.route(
    "/delete-student/<int:id>",
    methods=["POST"]
)
@login_required
def delete_student(id):

    student = db.session.get(
        Student,
        id
    )

    if student is None:
        flash("Student record was not found.")
        return redirect(url_for("students"))

    try:
        db.session.delete(student)
        db.session.commit()

        flash("Student deleted successfully.")

    except Exception:
        db.session.rollback()

        logger.exception("Student deletion failed.")

        flash("Unable to delete student.")

    return redirect(url_for("students"))


# --------------------------------------------------
# APPLICATION STARTUP
# --------------------------------------------------

if __name__ == "__main__":

    os.makedirs(
        app.instance_path,
        exist_ok=True
    )

    with app.app_context():
        db.create_all()

    app.run(
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
