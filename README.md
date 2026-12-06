# AUT-01: LiDAR Point-Cloud Range-Decay & Confidence Telemetry

**Project / Topic ID:** AUT-01 (Pillar 7, Concept 01)  
**Author:** Kaizer Nathan R. Canales  
**Department:** Department of Electronics Engineering, Technological University of the Philippines, Manila

---

## Overview

This project extends a Flask web application with an automated telemetry pipeline for auditing, statistically analyzing, and visualizing LiDAR point-cloud data from `pointcloud_dataset.csv` (Construction Point Cloud Dataset). Users can filter point-cloud subsets, compare two clouds side by side, inspect 8-bin range-decay tables, and view three static charts alongside two scan-progression animations on the `/lidar` dashboard.

---

## Dataset Information

- **Dataset File:** `pointcloud_dataset.csv` (Construction Point Cloud Dataset; synthetic/simulated data modeling LiDAR scan points, return intensity/confidence, positional noise, missing flags, and error correction magnitudes)
- **Dataset URL:** `[https://www.kaggle.com/datasets/colabsss/construction-point-cloud-dataset]`
- **License:** CC0 (Public Domain Dedication) — permitted for unrestricted use, modification, and redistribution without copyright restriction
- **Variables & Units:**
  - `cloud_name`: Point-cloud group identifier
  - `x`, `y`, `z`, and computed Euclidean range ($r = \sqrt{x^2 + y^2 + z^2}$): Meters ($\text{m}$)
  - `intensity`: Return intensity / confidence in normalized or sensor units
  - `normal_x`, `normal_y`, `normal_z`: Surface normal vector components
  - `noise_level`, `correction_magnitude`: Positional noise and error correction magnitudes in sensor units
  - `missing_flag`: Binary indicator (`0` or `1`) for flagged/missing returns
  - `scan_step`: Sequential scan progression step index
- **Unique Filtering & Analytics:**
  - Cloud subset filter (`ALL Clouds` or a selected `cloud_name`)
  - Optional `missing_flag=1` exclusion toggle (`exclude_missing`)
  - Two-group comparison (`Group A` vs. `Group B`, e.g., `Cloud_3` vs. `Cloud_20`)
  - 8-bin range-decay aggregation across computed range intervals

---

## Retained Foundation vs. New Features

- **Retained from Activity 10:** Flask app setup, SQLAlchemy and Flask-Login authentication (registration, login, logout), base layout and navigation templates (`base.html`, `home.html`, `about.html`, `login.html`, `register.html`, `logout.html`, `students.html`, `contact.html`, `404.html`), forms (`forms.py`), models (`models.py`), and shared styles (`static/css/style.css`).
- **Added for AUT-01 Telemetry:** Data loading and cleaning audit (`data_loader.py`), Euclidean range calculation, two-group comparison, and 8-bin range-decay statistics (`processing.py`), static chart and GIF animation generation (`visualizations.py`), configuration (`config.py`), and the protected `/lidar` dashboard and output route (`/lidar/outputs/<path:filename>`) in `app.py`.

---

## Local Setup & Installation

1. **Clone the repository and enter the project folder:**
   ```bash
   git clone [https://github.com/](https://github.com/)Parcival-prog/EDS_1097_Canales.git
   cd EDS_1097_Canales
