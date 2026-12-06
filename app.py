
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from forms import RegisterForm, LoginForm
from models import db, User, Student
import os

app = Flask(__name__, instance_relative_config=True)

PROJECT_ID = "AUT-01: Pillar 7, Concept 01"
PROJECT_TITLE = "LiDAR Point-Cloud Range-Decay & Confidence Telemetry"

@app.context_processor
def inject_project_info():
    return {
        "project_id": PROJECT_ID,
        "project_title": PROJECT_TITLE,
    }

current_working_directory = os.getcwd()
static_folder_path = app.static_folder
print(f"DEBUG: Current working directory (os.getcwd()): {current_working_directory}")
print(f"DEBUG: Flask static folder (app.static_folder): {static_folder_path}")
print(f"DEBUG: Does static folder exist at app.static_folder? {os.path.isdir(static_folder_path)}")

css_file_path = os.path.join(static_folder_path, 'css', 'style.css')
image_file_path = os.path.join(static_folder_path, 'images', 'TUP.png')
print(f"DEBUG: Expected style.css path: {css_file_path}")
print(f"DEBUG: Does style.css exist at expected path? {os.path.exists(css_file_path)}")
print(f"DEBUG: Expected TUP.png path: {image_file_path}")
print(f"DEBUG: Does TUP.png exist at expected path? {os.path.exists(image_file_path)}")

app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login' 

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash("Email already registered.")
            return redirect(url_for('register'))
        hashed_pw = generate_password_hash(form.password.data)
        user = User(email=form.email.data, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful!")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        print("Form submitted!")
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('students'))
        else:
            flash("Invalid email or password.")
    else:
        print("Validation failed.")
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return render_template('logout.html')

@app.route('/students')
@login_required
def students():
    students = Student.query.order_by(Student.full_name).all()
    return render_template('students.html', students=students)

@app.route('/add-student', methods=['POST'])
@login_required
def add_student():
    name = request.form['name']
    email = request.form['email']
    student = Student(full_name=name, email=email)
    db.session.add(student)
    db.session.commit()
    return redirect(url_for('students'))

@app.route('/delete-student/<int:id>')
@login_required
def delete_student(id):
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    return redirect(url_for('students'))

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

from pathlib import Path
from flask import send_from_directory, render_template_string
from flask_login import login_required

from config import (
    DATASET_METADATA,
    DEFAULT_GROUP_A,
    DEFAULT_GROUP_B,
    OUTPUT_DIR,
)
from data_loader import filter_pointcloud_data, get_available_groups, load_pointcloud_data
from processing import compare_two_groups, compute_range_decay_bins, summarize_group
from visualizations import generate_animations, generate_static_charts

lidar_df = load_pointcloud_data(include_missing=True)
lidar_groups = get_available_groups(lidar_df)
lidar_group_a = DEFAULT_GROUP_A if DEFAULT_GROUP_A in lidar_groups else (lidar_groups[0] if lidar_groups else "")
lidar_group_b = (
    DEFAULT_GROUP_B
    if DEFAULT_GROUP_B in lidar_groups
    else (lidar_groups[1] if len(lidar_groups) > 1 else lidar_group_a)
)
lidar_static = generate_static_charts(lidar_df, group_a=lidar_group_a, group_b=lidar_group_b)
lidar_anims = generate_animations(lidar_df, group_a=lidar_group_a, group_b=lidar_group_b)

LIDAR_TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{{ meta.project_id }} — {{ meta.project_title }}</title>
  <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
</head>
<body>
  <div class="lidar-shell">
    <div class="topbar">
      <div class="nav-links">
        <a href="{{ url_for('home') }}">Home</a>
        <a href="{{ url_for('students') }}">Students</a>
      </div>
      <div class="nav-links">
        <span class="user-badge">Operator: {{ current_user.email }}</span>
        <a href="{{ url_for('logout') }}">Logout</a>
      </div>
    </div>

    <div class="lidar-header">
      <span class="auth-tag">// Research Telemetry &amp; Statistical Dashboard</span>
      <h1>{{ meta.project_id }}: {{ meta.project_title }}</h1>
      <p class="lidar-meta">
        <strong>Topic ID:</strong> {{ meta.project_id }} |
        <strong>Project Title:</strong> {{ meta.project_title }} |
        <strong>Dataset Source:</strong> {{ meta.dataset_name }} |
        <strong>Selected Subset:</strong> {{ selected_group }} |
        <strong>Observations Analyzed:</strong> {{ filtered_summary.count }}
      </p>
      <p class="lidar-meta">
        <strong>Range Formula:</strong> <code>{{ meta.range_formula }}</code> |
        <strong>Units:</strong> Range in meters (m); intensity &amp; confidence in normalized/sensor units; noise &amp; correction in sensor units |
        <strong>Groups Compared:</strong> {{ group_a }} vs. {{ group_b }} |
        <strong>Scan / Range Span:</strong> Ordered across scan steps and 8 range bins
      </p>
    </div>

    <div class="lidar-notice">
      <strong>Synthetic Data Disclosure:</strong> {{ meta.disclosure }}
    </div>

    <form class="panel-card lidar-controls" method="get" action="{{ url_for('lidar_dashboard') }}">
      <div class="control-group">
        <label for="group_filter">Filter Cloud</label>
        <select id="group_filter" name="group_filter">
          <option value="ALL" {% if selected_group == "ALL" %}selected{% endif %}>ALL Clouds</option>
          {% for g in groups %}
            <option value="{{ g }}" {% if selected_group == g %}selected{% endif %}>{{ g }}</option>
          {% endfor %}
        </select>
      </div>

      <div class="control-group">
        <label for="group_a">Group A</label>
        <select id="group_a" name="group_a">
          {% for g in groups %}
            <option value="{{ g }}" {% if group_a == g %}selected{% endif %}>{{ g }}</option>
          {% endfor %}
        </select>
      </div>

      <div class="control-group">
        <label for="group_b">Group B</label>
        <select id="group_b" name="group_b">
          {% for g in groups %}
            <option value="{{ g }}" {% if group_b == g %}selected{% endif %}>{{ g }}</option>
          {% endfor %}
        </select>
      </div>

      <div class="control-group checkbox-group">
        <label class="checkbox-label">
          <input type="checkbox" name="exclude_missing" value="1" {% if exclude_missing %}checked{% endif %}>
          Exclude missing_flag=1
        </label>
      </div>

      <div class="control-group checkbox-group">
        <label class="checkbox-label">
          <input type="checkbox" name="regen" value="1">
          Regenerate charts &amp; animations
        </label>
      </div>

      <button type="submit">Apply</button>
    </form>

    <h2 class="lidar-section-title">// Data Cleaning Summary &amp; Cleaned Preview</h2>
    <div class="cards-grid">
      <div class="panel-card">
        <h3>Cleaning Summary</h3>
        <p><strong>Raw Rows:</strong> {{ cleaning_summary.raw_rows }}</p>
        <p><strong>Missing Values:</strong> {{ cleaning_summary.missing_cells }}</p>
        <p><strong>Duplicates:</strong> {{ cleaning_summary.duplicates }}</p>
        <p><strong>Conversions:</strong> {{ cleaning_summary.conversions }}</p>
        <p><strong>Exclusions:</strong> {{ cleaning_summary.exclusions }}</p>
        <p><strong>Final Row Count:</strong> {{ cleaning_summary.final_rows }}</p>
      </div>
      <div class="panel-card" style="grid-column: span 2;">
        <h3>Engineering Finding — Data Cleaning &amp; Integrity</h3>
        <p>
          Auditing missing values, duplicates, type conversions, and <code>missing_flag</code>
          exclusions prevents corrupted or low-confidence returns in <code>{{ meta.dataset_name }}</code>
          from biasing summary statistics and range-decay curves across <strong>{{ selected_group }}</strong>.
        </p>
      </div>
    </div>

    <div class="panel-card table-wrap">
      <h3>Cleaned-Data Preview (Top {{ preview_rows|length }} Rows)</h3>
      {% if preview_rows %}
        <table>
          <thead>
            <tr>
              {% for col in preview_rows[0].keys() %}
                <th>{{ col }}</th>
              {% endfor %}
            </tr>
          </thead>
          <tbody>
            {% for r in preview_rows %}
              <tr>
                {% for val in r.values() %}
                  <td>{{ "%.4f"|format(val) if val is float else val }}</td>
                {% endfor %}
              </tr>
            {% endfor %}
          </tbody>
        </table>
      {% else %}
        <p>No rows available for the current filter selection.</p>
      {% endif %}
    </div>

    <h2 class="lidar-section-title">// Summary Statistics &amp; Group Comparison</h2>
    <div class="cards-grid">
      <div class="panel-card">
        <h3>Filtered Subset ({{ selected_group }})</h3>
        <p><strong>Points:</strong> {{ filtered_summary.count }}</p>
        <p><strong>Mean Range:</strong> {{ "%.3f"|format(filtered_summary.range_mean) if filtered_summary.range_mean is not none else "N/A" }}</p>
        <p><strong>Mean Intensity:</strong> {{ "%.4f"|format(filtered_summary.intensity_mean) if filtered_summary.intensity_mean is not none else "N/A" }}</p>
        <p><strong>Range–Intensity Corr:</strong> {{ "%.4f"|format(filtered_summary.range_intensity_corr) if filtered_summary.range_intensity_corr is not none else "N/A" }}</p>
        <p class="lidar-meta">
          <strong>Finding:</strong> Summarizes observation volume, average distance (m), mean return intensity,
          and linear correlation with range for <strong>{{ selected_group }}</strong>.
        </p>
      </div>
      <div class="panel-card">
        <h3>{{ group_a }}</h3>
        <p><strong>Points:</strong> {{ comparison.group_a.summary.count }}</p>
        <p><strong>Mean Range:</strong> {{ "%.3f"|format(comparison.group_a.summary.range_mean) if comparison.group_a.summary.range_mean is not none else "N/A" }}</p>
        <p><strong>Mean Intensity:</strong> {{ "%.4f"|format(comparison.group_a.summary.intensity_mean) if comparison.group_a.summary.intensity_mean is not none else "N/A" }}</p>
        <p class="lidar-meta">
          <strong>Finding:</strong> Establishes baseline range (m) and return intensity for group <strong>{{ group_a }}</strong>.
        </p>
      </div>
      <div class="panel-card">
        <h3>{{ group_b }}</h3>
        <p><strong>Points:</strong> {{ comparison.group_b.summary.count }}</p>
        <p><strong>Mean Range:</strong> {{ "%.3f"|format(comparison.group_b.summary.range_mean) if comparison.group_b.summary.range_mean is not none else "N/A" }}</p>
        <p><strong>Mean Intensity:</strong> {{ "%.4f"|format(comparison.group_b.summary.intensity_mean) if comparison.group_b.summary.intensity_mean is not none else "N/A" }}</p>
        <p class="lidar-meta">
          <strong>Finding:</strong> Establishes comparison baseline range (m) and return intensity for group <strong>{{ group_b }}</strong>.
        </p>
      </div>
    </div>

    <h2 class="lidar-section-title">// Static Visualizations (3)</h2>
    <div class="media-grid">
      <div class="panel-card media-box">
        <h3>1. Intensity vs. Computed Range</h3>
        <img src="{{ url_for('serve_lidar_output', filename=static_files.intensity_vs_range) }}" alt="Intensity vs Range">
        <p class="lidar-meta">
          <strong>Finding:</strong> Plots point intensity/confidence against Euclidean range (m) with a linear trend
          line to show signal attenuation over distance.
        </p>
      </div>
      <div class="panel-card media-box">
        <h3>2. Group Comparison ({{ group_a }} vs. {{ group_b }})</h3>
        <img src="{{ url_for('serve_lidar_output', filename=static_files.group_comparison) }}" alt="Group Comparison">
        <p class="lidar-meta">
          <strong>Finding:</strong> Compares mean intensity, mean noise, and mean correction between
          <strong>{{ group_a }}</strong> and <strong>{{ group_b }}</strong> across sensor/dataset units.
        </p>
      </div>
      <div class="panel-card media-box">
        <h3>3. Confidence Decay Across Range Bins</h3>
        <img src="{{ url_for('serve_lidar_output', filename=static_files.decay_bins) }}" alt="Decay Bins">
        <p class="lidar-meta">
          <strong>Finding:</strong> Tracks binned mean intensity/confidence across range bin midpoints (m) to isolate
          distance-driven signal degradation.
        </p>
      </div>
    </div>

    <h2 class="lidar-section-title">// Animations (2)</h2>
    <div class="media-grid">
      <div class="panel-card media-box">
        <h3>1. Scan Progression (Range vs. Intensity)</h3>
        <img src="{{ url_for('serve_lidar_output', filename=anim_files.range_sweep) }}" alt="Range Sweep Animation">
        <p class="lidar-meta">
          <strong>Frames &amp; Finding:</strong> Each frame advances through scan steps (up to 60 frames at 8 fps),
          cumulatively revealing points up to the active scan step to show how range–intensity coverage evolves.
        </p>
      </div>
      <div class="panel-card media-box">
        <h3>2. Cumulative Intensity ({{ group_a }} vs. {{ group_b }})</h3>
        <img src="{{ url_for('serve_lidar_output', filename=anim_files.group_evolution) }}" alt="Group Evolution Animation">
        <p class="lidar-meta">
          <strong>Frames &amp; Finding:</strong> Each frame steps along sequential point indices (up to 60 frames at 8 fps)
          and updates the expanding mean intensity for <strong>{{ group_a }}</strong> vs. <strong>{{ group_b }}</strong>
          to show running stabilization and group divergence.
        </p>
      </div>
    </div>

    <h2 class="lidar-section-title">// Range-Decay Bin Table ({{ selected_group }})</h2>
    <div class="panel-card table-wrap">
      <table>
        <thead>
          <tr>
            <th>Range Bin</th>
            <th>Points</th>
            <th>Mean Range (m)</th>
            <th>Mean Intensity</th>
            <th>Mean Noise</th>
            <th>Mean Correction</th>
          </tr>
        </thead>
        <tbody>
          {% for _, row in decay_table.iterrows() %}
            <tr>
              <td>{{ row.range_bin_label }}</td>
              <td>{{ row["count"] }}</td>
              <td>{{ "%.3f"|format(row.range_mid) if row.range_mid == row.range_mid else "N/A" }}</td>
              <td>{{ "%.4f"|format(row.intensity_mean) if row.intensity_mean == row.intensity_mean else "N/A" }}</td>
              <td>{{ "%.5f"|format(row.noise_mean) if row.noise_mean == row.noise_mean else "N/A" }}</td>
              <td>{{ "%.5f"|format(row.correction_mean) if row.correction_mean == row.correction_mean else "N/A" }}</td>
            </tr>
          {% endfor %}
        </tbody>
      </table>
      <p class="lidar-meta">
        <strong>Finding:</strong> Breaks down point counts, bin midpoint ranges (m), mean intensity, mean noise, and
        mean correction across distance intervals so you can pinpoint where noise rises and correction is strongest.
      </p>
    </div>
  </div>
</body>
</html>
"""

def build_cleaning_summary(raw_df, cleaned_df, exclude_missing: bool):
    missing_cells = int(raw_df.isna().sum().sum()) if hasattr(raw_df, "isna") else 0
    duplicates = int(raw_df.duplicated().sum()) if hasattr(raw_df, "duplicated") else 0
    excluded_flagged = (
        int((raw_df["missing_flag"] == 1).sum())
        if (exclude_missing and "missing_flag" in raw_df.columns)
        else 0
    )
    return {
        "raw_rows": len(raw_df),
        "missing_cells": missing_cells,
        "duplicates": duplicates,
        "conversions": "Numeric coercion & derived range/bin fields",
        "exclusions": f"exclude_missing={exclude_missing} (flagged rows: {excluded_flagged})",
        "final_rows": len(cleaned_df),
    }

@app.route("/lidar")
@login_required
def lidar_dashboard():
    global lidar_static, lidar_anims

    selected_group = request.args.get("group_filter", "ALL")
    group_a = request.args.get("group_a", lidar_group_a)
    group_b = request.args.get("group_b", lidar_group_b)
    exclude_missing = request.args.get("exclude_missing") == "1"
    regen = request.args.get("regen") == "1"

    if regen:
        lidar_static = generate_static_charts(lidar_df, group_a=group_a, group_b=group_b)
        lidar_anims = generate_animations(lidar_df, group_a=group_a, group_b=group_b)

    filtered_df = filter_pointcloud_data(
        lidar_df,
        group_name=selected_group,
        exclude_missing=exclude_missing,
    )

    cleaning_summary = build_cleaning_summary(lidar_df, filtered_df, exclude_missing)
    preview_rows = filtered_df.head(8).to_dict(orient="records") if hasattr(filtered_df, "head") else []

    return render_template_string(
        LIDAR_TEMPLATE,
        meta=DATASET_METADATA,
        groups=lidar_groups,
        selected_group=selected_group,
        group_a=group_a,
        group_b=group_b,
        exclude_missing=exclude_missing,
        cleaning_summary=cleaning_summary,
        preview_rows=preview_rows,
        filtered_summary=summarize_group(filtered_df),
        comparison=compare_two_groups(lidar_df, group_a=group_a, group_b=group_b),
        decay_table=compute_range_decay_bins(filtered_df, bins=8),
        static_files={k: Path(v).name for k, v in lidar_static.items()},
        anim_files={k: Path(v).name for k, v in lidar_anims.items()},
    )

@app.route("/lidar/outputs/<path:filename>")
@login_required
def serve_lidar_output(filename: str):
    return send_from_directory(OUTPUT_DIR, filename)


if __name__ == '__main__':
    if not os.path.exists(os.path.join(app.instance_path, 'app.db')):
        os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        db.create_all()
    app.run(debug=True)