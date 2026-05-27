# Kalman Filter MVP Plan: **GeoLife GPS Trajectory Denoiser**

## 0. Recommended project idea

Build a small web app called **GeoLife Kalman GPS Denoiser**.

The app loads a real GPS trajectory, treats the recorded GPS coordinates as noisy observations, applies a Kalman Filter, and visualizes:

```text
Raw GPS path  →  Kalman-filtered path
```

The result will be visually strong because the browser can show an interactive map, before/after trajectory lines, path-length comparison, jitter-reduction metrics, and a time-series chart of correction distance.

I recommend this over a plain CSV line-chart project because a GPS trajectory demo is easier to explain in class: “GPS measurements jump around because of sensor noise; Kalman filtering estimates a smoother hidden path.”

The dataset I recommend is **Microsoft GeoLife GPS Trajectories**. Microsoft describes it as GPS trajectories collected by 182 users from April 2007 to August 2012, stored as timestamped latitude, longitude, and altitude points. The download page lists the file as **Geolife Trajectories 1.3.zip**, size **298.7 MB**, with **17,621 trajectories**, about **1.2 million kilometers**, and **48,000+ hours** of trajectory duration. ([microsoft.com](https://www.microsoft.com/en-us/download/details.aspx?id=52367))

---

# 1. Dataset research

## 1.1 Candidate datasets

| Dataset | Best use for this assignment | Size / access | Login needed? | Notes |
|---|---:|---:|---:|---|
| **Microsoft GeoLife GPS Trajectories** | Best visual MVP: map-based GPS path denoising | 298.7 MB ZIP from Microsoft Download Center | No platform account needed for the Microsoft download page; use manual download if scripted download fails | Strong visual demo. Use only a tiny extracted route in the app, not the full ZIP. Microsoft asks users to cite the GeoLife papers listed on the dataset page. ([microsoft.com](https://www.microsoft.com/en-us/download/details.aspx?id=52367)) |
| **UCI Human Activity Recognition Using Smartphones** | 3-axis accelerometer/gyroscope signal smoothing | 58.2 MB from UCI | No Kaggle login needed if downloaded from UCI | Good alternative. UCI lists triaxial accelerometer, triaxial gyroscope, activity labels, subject IDs, and a CC BY 4.0 license. ([archive.ics.uci.edu](https://archive.ics.uci.edu/dataset/240/human%2Bactivity%2Brecognition%2Busing%2Bsmartphones)) |
| **UCI Air Quality** | Simple time-series smoothing of pollutant sensor readings | 1.5 MB from UCI | No Kaggle login needed if downloaded from UCI | Very easy to implement, but less visually impressive. It has 9,358 hourly observations from chemical sensors and reference analyzers; missing values are marked as `-200`. UCI states commercial use is excluded, so this is safer as a school/research-only demo. ([archive.ics.uci.edu](https://archive.ics.uci.edu/dataset/360/air%2Bquality)) |
| **MIT-BIH Arrhythmia Database** | ECG waveform denoising / smoothing | 73.5 MB ZIP or individual records through WFDB | No PhysioNet credential needed for this open-access dataset | Good signal-processing demo. PhysioNet states anyone can access the files under the specified license; WFDB can read record `100` directly from PhysioNet. ([physionet.org](https://physionet.org/content/mitdb/1.0.0/)) ([wfdb.io](https://wfdb.io/software/python.html)) |
| **NGSIM Vehicle Trajectories** | Vehicle trajectory smoothing | Public DOT/data.gov dataset | No account for data.gov CSV/API access | Visually interesting, but preprocessing is more annoying. It contains vehicle locations every 0.1 seconds from video-transcribed traffic data; data.gov lists it as public with CC BY-SA 3.0. ([catalog.data.gov](https://catalog.data.gov/dataset/next-generation-simulation-ngsim-vehicle-trajectories-and-supporting-data)) |

## 1.2 Kaggle note

Some of these datasets have Kaggle mirrors. Avoid Kaggle for the default MVP because it adds account/API-token friction. Kaggle’s own docs say programmatic access requires authentication through OAuth or an API key from the user’s Kaggle account settings. ([kaggle.com](https://www.kaggle.com/docs/api?utm_source=chatgpt.com))

Use Kaggle only when absolutely necessary:

```bash
pip install kaggle
kaggle auth login
# or place kaggle.json / access_token under ~/.kaggle/
```

---

# 2. Chosen MVP

## Project title

```text
GeoLife Kalman GPS Denoiser
```

## Core story

A GPS logger records a user’s movement as latitude/longitude points. Because GPS observations can be noisy, the path may contain small unrealistic jumps. A Kalman Filter estimates the hidden smooth position and velocity over time.

## Main visual output

The browser should show:

```text
1. Interactive map
   - Raw GPS polyline
   - Kalman-filtered polyline
   - Start/end markers

2. Metrics cards
   - Number of GPS points
   - Time duration
   - Raw path length
   - Filtered path length
   - Average correction distance
   - Jitter reduction score

3. Time-series chart
   - Correction distance over time
   - Optional speed before/after

4. Browser terminal/log panel
   - Dataset loaded
   - Kalman parameters
   - Number of points processed
```

Leaflet is a good choice for the interactive map because it is an open-source JavaScript library for mobile-friendly interactive maps, and Chart.js is a good lightweight charting choice for browser time-series plots. ([leafletjs.com](https://leafletjs.com/)) ([chartjs.org](https://www.chartjs.org/))

---

# 3. Environment setup

## 3.1 Recommended Python version

Use **Python 3.13** because the assignment mentions Python 3.13 or later.

The Kalman library should be **pykalman**, not FilterPy, for this MVP. `pykalman` is actively updated and its PyPI metadata currently lists Python `>=3.10,<3.15`, including Python 3.13 and 3.14 classifiers. It implements Kalman Filter, Kalman Smoother, Unscented Kalman Filter, and EM parameter learning. ([pypi.org](https://pypi.org/project/pykalman/)) ([pykalman.readthedocs.io](https://pykalman.readthedocs.io/en/latest/))

## 3.2 Conda environment

Create the environment:

```bash
conda create -n kalman-geolife python=3.13 -y
conda activate kalman-geolife
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3.3 `requirements.txt`

Use this as the first version:

```txt
flask>=3.1,<4
numpy>=2.1,<3
pandas>=2.2,<3
scipy>=1.15,<2
pykalman>=0.11.2,<0.12
requests>=2.32,<3
python-dotenv>=1.0,<2
pytest>=8.0,<9
```

## 3.4 Optional `environment.yml`

```yaml
name: kalman-geolife
channels:
  - conda-forge
dependencies:
  - python=3.13
  - pip
  - pip:
      - -r requirements.txt
```

---

# 4. Dataset handling plan

Do **not** commit the full GeoLife ZIP to GitHub.

Recommended strategy:

```text
GitHub repo:
  - commit scripts/download_geolife.py
  - commit scripts/prepare_sample.py
  - commit data/README.md
  - optionally commit one tiny processed demo CSV if allowed by your course submission rules

Ignored:
  - data/raw/
  - data/external/
  - large ZIP files
```

## 4.1 Manual download path

From the Microsoft Download Center, click **Download** for `Geolife Trajectories 1.3.zip`. The page’s install instruction is simply “Click Download and follow the instructions.” ([microsoft.com](https://www.microsoft.com/en-us/download/details.aspx?id=52367))

## 4.2 Scripted download path

The download script can try this:

```bash
mkdir -p data/raw

wget -O "data/raw/Geolife Trajectories 1.3.zip" \
"https://download.microsoft.com/download/f/4/8/f4894aa5-fdbc-481e-9285-d5f8c4c4f039/Geolife%20Trajectories%201.3.zip"
```

If `wget` fails because Microsoft changes the download URL, use the manual download page and place the ZIP here:

```text
data/raw/Geolife Trajectories 1.3.zip
```

## 4.3 Prepared sample CSV

The preprocessing script should extract one manageable trajectory and write:

```text
data/processed/demo_route.csv
```

CSV schema:

```csv
timestamp,latitude,longitude,altitude_m
2008-10-23T02:53:04,39.984702,116.318417,492.0
...
```

Selection rule for the script:

```text
1. Scan GeoLife .plt files.
2. Choose a route with 300–1500 points.
3. Prefer routes with dense timestamps and no huge time gap.
4. Save only columns needed by the app.
5. Limit to the first 800 points for fast web rendering.
```

---

# 5. GitHub repository design

Recommended structure:

```text
kalman-geolife-denoiser/
├── README.md
├── requirements.txt
├── environment.yml
├── pyproject.toml
├── .gitignore
├── app.py
├── main.py
├── data/
│   ├── README.md
│   └── processed/
│       └── demo_route.csv              # optional tiny sample
├── scripts/
│   ├── download_geolife.py
│   └── prepare_sample.py
├── src/
│   └── kalman_geolife/
│       ├── __init__.py
│       ├── kalman_filter.py            # required KalmanFilter class
│       ├── operation.py                # required Operation class
│       ├── data_loader.py
│       ├── geo.py
│       ├── metrics.py
│       └── service_logger.py
├── templates/
│   └── index.html
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── app.js
│   └── vendor/
│       ├── leaflet/
│       └── chartjs/
└── tests/
    ├── test_kalman_filter.py
    └── test_operation.py
```

## `.gitignore`

```gitignore
__pycache__/
*.pyc
.env
.venv/
venv/
.ipynb_checkpoints/

data/raw/
data/external/
*.zip

# Keep processed sample only if intentionally added.
# Otherwise ignore all generated processed data.
# data/processed/*.csv
```

---

# 6. Required class design

The assignment requires at least:

```text
1. Kalman Filter Class
2. Operation Class
```

You can have more classes/modules, but these two should clearly exist.

## 6.1 `KalmanFilter` class

File:

```text
src/kalman_geolife/kalman_filter.py
```

Purpose:

```text
Configure and run pykalman.KalmanFilter for 2D GPS trajectory smoothing.
```

Important: this class is a **wrapper** around `pykalman.KalmanFilter`. You are not reimplementing the Kalman algorithm from scratch.

Suggested interface:

```python
class KalmanFilter:
    def __init__(
        self,
        process_variance: float = 1.0,
        measurement_variance: float = 25.0,
        use_smoother: bool = False,
    ):
        ...

    def filter_positions(
        self,
        timestamps: list,
        x_m: np.ndarray,
        y_m: np.ndarray,
    ) -> dict:
        ...
```

Expected output:

```python
{
    "x_filtered_m": np.ndarray,
    "y_filtered_m": np.ndarray,
    "vx_filtered_mps": np.ndarray,
    "vy_filtered_mps": np.ndarray,
    "state_covariances": np.ndarray,
}
```

## 6.2 `Operation` class

File:

```text
src/kalman_geolife/operation.py
```

Purpose:

```text
Load dataset, run coordinate conversion, call KalmanFilter, compute metrics, and return web-ready JSON.
```

Suggested interface:

```python
class Operation:
    def __init__(self, config: dict | None = None):
        ...

    def initialization(self) -> None:
        ...

    def operation(
        self,
        route_csv: str,
        process_variance: float,
        measurement_variance: float,
        use_smoother: bool = False,
        inject_noise_m: float = 0.0,
    ) -> dict:
        ...

    def destroy(self) -> None:
        ...
```

The web server should import and call `Operation`, not duplicate the filtering logic.

```python
from src.kalman_geolife.operation import Operation

op = Operation()
op.initialization()
result = op.operation(
    route_csv="data/processed/demo_route.csv",
    process_variance=1.0,
    measurement_variance=25.0,
)
op.destroy()
```

---

# 7. Kalman model specification

## 7.1 State vector

Use a constant-velocity 2D model:

```text
state = [x, y, vx, vy]
```

Where:

```text
x, y = local position in meters
vx, vy = velocity in meters/second
```

GPS gives latitude/longitude, but the Kalman Filter should work in meters. Convert latitude/longitude into local metric coordinates around the first GPS point:

```text
x ≈ EarthRadius * cos(lat0) * (lon - lon0)
y ≈ EarthRadius * (lat - lat0)
```

Then convert filtered `x, y` back to latitude/longitude for map display.

## 7.2 Observation vector

```text
observation = [x_measured, y_measured]
```

Observation matrix:

```text
H =
[[1, 0, 0, 0],
 [0, 1, 0, 0]]
```

## 7.3 Transition matrix

For each time interval `dt`:

```text
F =
[[1, 0, dt, 0 ],
 [0, 1, 0,  dt],
 [0, 0, 1,  0 ],
 [0, 0, 0,  1 ]]
```

`pykalman` supports time-varying parameters by passing arrays whose first axis is the number of time steps, so the implementation can use a different `F` for every timestamp gap. ([pykalman.readthedocs.io](https://pykalman.readthedocs.io/en/latest/))

## 7.4 Process and measurement noise

Expose these as UI sliders:

```text
process_variance:
  Low value  → smoother but may lag behind turns
  High value → follows motion changes more aggressively

measurement_variance:
  Low value  → trusts raw GPS more
  High value → trusts model prediction more
```

Suggested defaults:

```text
process_variance = 1.0
measurement_variance = 25.0
```

Interpreting `measurement_variance = 25.0`:

```text
GPS standard deviation ≈ sqrt(25) = 5 meters
```

## 7.5 Optional noise injection

Add an optional checkbox:

```text
Simulate extra GPS noise
```

Default should be off.

When enabled, add Gaussian noise in local meters before filtering:

```text
x_noisy = x + Normal(0, inject_noise_m)
y_noisy = y + Normal(0, inject_noise_m)
```

This makes the filter effect visually obvious, but the UI and README must clearly say that this is a demonstration mode. The default demo should use the raw GeoLife measurements directly.

---

# 8. Web viewer design

## 8.1 Backend

Use Flask.

Flask’s own documentation says the development server is normally only accessible from the local computer, and that adding `--host=0.0.0.0` makes it listen on public IPs. It also warns that the debugger is a security risk, so for class demo on a trusted LAN, run without debug mode. ([flask.palletsprojects.com](https://flask.palletsprojects.com/en/stable/quickstart/))

Routes:

```text
GET /
  Render templates/index.html

GET /api/run
  Query parameters:
    route=demo_route.csv
    process_variance=1.0
    measurement_variance=25.0
    use_smoother=false
    inject_noise_m=0.0

  Returns:
    JSON containing raw coordinates, filtered coordinates, metrics, and logs

GET /api/routes
  Returns available processed route CSV files

GET /health
  Returns {"status": "ok"}
```

## 8.2 Frontend

Use:

```text
HTML: templates/index.html
CSS: static/css/style.css
JS: static/js/app.js
Map: Leaflet
Charts: Chart.js
```

Recommended layout:

```text
---------------------------------------------------------
GeoLife Kalman GPS Denoiser
Kalman Filter noise removal demo using real GPS trajectory
---------------------------------------------------------

[ Map panel: raw path + filtered path ] [ Control panel ]
                                      [ Metrics cards  ]
                                      [ Browser logs   ]

[ Chart: correction distance over time ]
[ Chart or SVG: local XY trajectory fallback ]
```

## 8.3 Visual features

Required:

```text
- Raw GPS trajectory line
- Kalman filtered trajectory line
- Start marker
- End marker
- Legend
- Parameter controls
- Re-run button
- Metrics cards
```

Nice but still one-day feasible:

```text
- Toggle raw/filtered visibility
- Slider for process variance
- Slider for measurement variance
- Optional smoother checkbox
- Optional simulated noise checkbox
- Browser-side loading spinner
```

## 8.4 Offline robustness

Leaflet and Chart.js can be loaded through CDN during development, but for a class demo it is safer to vendor the minified JS/CSS files into:

```text
static/vendor/
```

The map background tiles may still need internet if you use OpenStreetMap tiles. To avoid a failed-looking demo in a no-internet classroom, include a fallback **local XY plot** using Chart.js or SVG. That fallback only depends on the filtered coordinates returned by Flask.

---

# 9. CLI design

`main.py` should run the same Operation class.

Example command:

```bash
python main.py \
  --input data/processed/demo_route.csv \
  --process-variance 1.0 \
  --measurement-variance 25.0 \
  --output data/processed/demo_route_filtered.csv
```

Expected CLI behavior:

```text
1. Load route CSV.
2. Convert GPS to local meters.
3. Run Kalman Filter.
4. Save filtered CSV.
5. Save optional static preview image or metrics JSON.
6. Log messages through logging, not standalone print().
```

Important assignment compliance:

```text
Do not scatter print() calls through the code.
Use Python logging or a service_logger.py wrapper.
```

Suggested logging pattern:

```python
# src/kalman_geolife/service_logger.py
import logging

logger = logging.getLogger("kalman_geolife")

def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="[%(levelname)s] %(message)s",
    )

def log_info(message: str, web_logs: list[str] | None = None) -> None:
    logger.info(message)
    if web_logs is not None:
        web_logs.append(message)
```

The CLI uses the logging stream. The web app returns `web_logs` inside JSON so the browser can display terminal-like output.

---

# 10. API output schema

`GET /api/run` should return:

```json
{
  "meta": {
    "dataset": "GeoLife GPS Trajectories",
    "route_name": "demo_route.csv",
    "num_points": 800,
    "duration_seconds": 3600.0,
    "process_variance": 1.0,
    "measurement_variance": 25.0,
    "use_smoother": false,
    "inject_noise_m": 0.0
  },
  "raw": [
    {"timestamp": "2008-10-23T02:53:04", "lat": 39.984702, "lon": 116.318417}
  ],
  "filtered": [
    {"timestamp": "2008-10-23T02:53:04", "lat": 39.984701, "lon": 116.318420}
  ],
  "series": {
    "time_seconds": [0, 1, 2],
    "correction_m": [0.0, 2.1, 1.7],
    "raw_speed_mps": [0.0, 1.2, 1.3],
    "filtered_speed_mps": [0.0, 1.0, 1.1]
  },
  "metrics": {
    "raw_path_length_m": 1234.5,
    "filtered_path_length_m": 1190.2,
    "average_correction_m": 3.4,
    "max_correction_m": 18.7,
    "jitter_reduction_percent": 42.0
  },
  "logs": [
    "Loaded 800 GPS points",
    "Ran Kalman filter with process_variance=1.0 and measurement_variance=25.0"
  ]
}
```

---

# 11. Implementation task plan

## Day 1 morning: repository and data

```text
1. Create conda environment.
2. Create GitHub repository.
3. Add requirements.txt, environment.yml, README.md, .gitignore.
4. Download GeoLife ZIP manually or through script.
5. Write prepare_sample.py.
6. Produce data/processed/demo_route.csv.
```

## Day 1 afternoon: backend and CLI

```text
1. Implement geo.py:
   - latlon_to_xy()
   - xy_to_latlon()
   - haversine_distance()
   - path_length()

2. Implement kalman_filter.py:
   - class KalmanFilter
   - build transition matrices
   - call pykalman.KalmanFilter
   - return filtered states

3. Implement operation.py:
   - class Operation
   - initialization()
   - operation()
   - destroy()

4. Implement main.py CLI.
5. Save filtered CSV and metrics JSON.
6. Add tests for output length and no NaN values.
```

## Day 2 morning: Flask web viewer

```text
1. Implement app.py.
2. Implement /api/run.
3. Implement templates/index.html.
4. Implement static/css/style.css.
5. Implement static/js/app.js.
6. Draw Leaflet raw/filtered polylines.
7. Draw Chart.js correction-distance chart.
```

## Day 2 afternoon: polish and demo

```text
1. Add sliders and rerun button.
2. Add metrics cards.
3. Add log panel.
4. Test from another PC using local IP and port.
5. Update README with screenshots and instructions.
6. Zip only program files, excluding raw GeoLife ZIP.
```

---

# 12. Run commands

## 12.1 Prepare data

```bash
conda activate kalman-geolife

python scripts/download_geolife.py
python scripts/prepare_sample.py \
  --raw-zip "data/raw/Geolife Trajectories 1.3.zip" \
  --output data/processed/demo_route.csv \
  --max-points 800
```

## 12.2 Run CLI

```bash
python main.py \
  --input data/processed/demo_route.csv \
  --process-variance 1.0 \
  --measurement-variance 25.0 \
  --output data/processed/demo_route_filtered.csv
```

## 12.3 Run web app locally

```bash
flask --app app run --host=127.0.0.1 --port=5050
```

Open:

```text
http://127.0.0.1:5050
```

## 12.4 Run web app for local network demo

Use this for the assignment demo:

```bash
flask --app app run --host=0.0.0.0 --port=5050
```

Find your PC’s IP:

```bash
hostname -I
```

Open from another PC on the same network:

```text
http://YOUR_PC_IP:5050
```

On Ubuntu with UFW enabled:

```bash
sudo ufw allow 5050/tcp
```

---

# 13. README content

Your `README.md` should include:

```text
1. Project title
2. Assignment goal
3. Dataset source and citation
4. Why Kalman Filter is appropriate
5. Project structure
6. Environment setup
7. Data download and preparation
8. CLI usage
9. Web usage
10. Local network demo instructions
11. Explanation of Kalman state vector
12. Screenshots
13. Known limitations
```

Important limitation to state:

```text
GeoLife does not provide hidden ground-truth clean GPS trajectories.
Therefore, this project reports smoothing and jitter-reduction metrics,
not true ground-truth denoising accuracy.
```

That honesty is important. You can still show that Kalman filtering reduces unrealistic high-frequency motion.

---

# 14. Assignment compliance checklist

```text
Uses Kalman Filter to remove/reduce noise from a dataset
Does not use NASA temperature dataset
Uses an open, real dataset
Has CLI program
Has Web Viewer program
Has KalmanFilter class
Has Operation class
Web app imports Operation class
Operation has initialization(), operation(), destroy()
Does not use standalone print() scattered in the code
Uses Python code
Uses HTML file
Uses CSS file
Has README.md
Has requirements.txt
Runs on Python 3.13 environment
Can be opened from another PC using IP and port
Raw large dataset is excluded from GitHub/ZIP
```

---


# 15. Expected visual output from Kalman filtering GeoLife GPS data

This section defines what the final browser demo should visually show when the Kalman Filter is applied to the GeoLife GPS dataset.

## 15.1 Main visual result: raw GPS path vs filtered GPS path

Using the GeoLife GPS dataset, the expected visual output is a before/after trajectory denoising demo:

```text
Raw GPS path  ->  Kalman-filtered path
```

The raw GPS path should be shown as the original sequence of latitude/longitude observations. The Kalman-filtered path should be shown as the smoother estimated trajectory after filtering.

In the browser, the map should show:

```text
Raw GPS path:        thin red/orange/gray line
Kalman filtered:     thicker blue/green line
Start point:         green marker
End point:           red marker
```

Conceptually, the result should look like this:

```text
Raw GPS path:

      x    x
   x     x
 x        x
   x    x
      x

Kalman-filtered path:

      -----
   ---     ---
---
```

The filtered line should generally look less shaky, less zig-zaggy, and more physically plausible than the raw GPS line. It should still follow the same overall route.

## 15.2 Expected map behavior for different route types

### Walking route

A walking trajectory is often the best visual demo because the person moves slowly and GPS error can be large compared with the distance moved between samples.

Expected visual effect:

```text
Raw path:
- small zigzags
- points jump left/right around streets
- stationary parts look like a scattered cloud

Filtered path:
- smoother line
- less random shaking
- stationary parts become more compact
```

### Vehicle route

A car, bus, or taxi trajectory may already look smooth because the vehicle moves faster and GPS noise is relatively smaller compared with displacement.

Expected visual effect:

```text
Raw path:
- already follows roads fairly well
- may contain occasional unrealistic jumps

Filtered path:
- almost overlaps the raw path
- removes small high-frequency jitter
- may slightly smooth sharp turns
```

This can still be a valid demo, but the difference may be subtle unless the map is zoomed in.

### Stop-and-go route

A route with pauses or slow movement can be visually useful.

Expected visual effect:

```text
Raw path while stopped:
- GPS points may form a small noisy blob

Filtered path while stopped:
- line stabilizes near one location
- less random wandering
```

This is one of the clearest ways to show that the Kalman Filter estimates a hidden true position from noisy observations.

## 15.3 Important expectation: the difference may not be dramatic

GeoLife GPS data is real-world GPS data, but it does not provide a separate clean ground-truth trajectory. Therefore, the Kalman Filter output should not be presented as a perfect correction.

Do not describe the result as:

```text
bad path -> perfect correct path
```

Describe it as:

```text
observed noisy path -> smoother estimated path
```

A realistic visual difference is:

```text
Raw path:       follows the same general route but has small local wiggles
Filtered path:  follows the same route with reduced wiggles
```

This is scientifically honest and still satisfies the assignment goal of using Kalman filtering to reduce noise.

## 15.4 Recommended browser layout for the visual output

The final page should look like a small GPS trajectory cleaning dashboard:

```text
+-------------------------------------------------------------+
| GeoLife Kalman GPS Denoiser                                 |
| Real GPS trajectory smoothing using Kalman Filter            |
+-------------------------------------------------------------+

+------------------------------------------+------------------+
|                                          | Parameters       |
| Interactive Map                          |                  |
|                                          | Process noise    |
|  red line: raw GPS                       | [ slider ]       |
|  blue line: filtered GPS                 |                  |
|                                          | Measurement noise|
|  green marker: start                     | [ slider ]       |
|  red marker: end                         |                  |
|                                          | [Run Filter]     |
+------------------------------------------+------------------+

+----------------+----------------+----------------+------------+
| GPS points     | Raw distance   | Filtered dist. | Avg corr.  |
| 800            | 2.41 km        | 2.32 km        | 4.8 m      |
+----------------+----------------+----------------+------------+

+-------------------------------------------------------------+
| Correction distance over time chart                         |
|                                                             |
| correction_m                                                |
|     /\       /\                                             |
| ___/  \_____/  \____                                        |
+-------------------------------------------------------------+

+-------------------------------------------------------------+
| Log panel                                                   |
| Loaded 800 GPS points                                       |
| Converted lat/lon to local meter coordinates                |
| Ran Kalman Filter                                           |
| Returned filtered trajectory                                |
+-------------------------------------------------------------+
```

## 15.5 Required visual components

The browser should include at least these components:

```text
1. Interactive map
   - raw GPS polyline
   - Kalman-filtered polyline
   - start marker
   - end marker
   - legend

2. Metrics cards
   - number of GPS points
   - raw path distance
   - filtered path distance
   - average correction distance
   - maximum correction distance
   - jitter reduction score

3. Correction-distance chart
   - x-axis: time or sample index
   - y-axis: distance between raw point and filtered point in meters

4. Parameter controls
   - process variance slider
   - measurement variance slider
   - optional smoother checkbox
   - optional simulated-noise checkbox

5. Log panel
   - loaded data message
   - Kalman parameters
   - number of processed points
   - completion message
```

## 15.6 Correction-distance chart

For every timestamp, compute the distance between the raw GPS observation and the filtered GPS estimate:

```text
correction distance = distance(raw GPS point, filtered GPS point)
```

Expected chart behavior:

```text
Small values most of the time
Large spikes where GPS jumps or the filter strongly corrects the path
```

Example interpretation:

```text
At most points, the filter corrected the GPS position by 1-5 meters.
At noisy points, the correction may increase to 10-30 meters.
```

This chart helps explain what the Kalman Filter changed even when the map paths look similar.

## 15.7 Speed comparison chart

A speed comparison chart is optional but useful. Raw GPS speed is often noisy because small GPS position errors become large speed errors after differentiation.

Expected result:

```text
Raw speed:
- more spikes
- unstable during stops

Filtered speed:
- smoother
- fewer unrealistic spikes
```

This can make the Kalman Filter effect more obvious than the map itself.

## 15.8 Local XY plot as an offline fallback

In addition to the map, include a simple local coordinate plot:

```text
x-axis: local east-west position in meters
y-axis: local north-south position in meters
```

This is useful because map tiles may require internet access. The local XY plot works offline because it only uses the processed coordinates returned by Flask.

Expected visual:

```text
Raw GPS:       noisy line in local coordinates
Filtered GPS:  smoother line in local coordinates
```

## 15.9 Expected slider behavior

### Measurement variance slider

This controls how much the filter distrusts GPS measurements.

Higher measurement variance:

```text
- smoother filtered path
- stronger correction
- more resistance to GPS jumps
- possible lag or corner-cutting
```

Lower measurement variance:

```text
- filtered path follows raw GPS more closely
- less smoothing
- less correction
```

### Process variance slider

This controls how flexible the motion model is.

Higher process variance:

```text
- filter adapts quickly to turns and acceleration
- less smoothing
- follows motion changes more aggressively
```

Lower process variance:

```text
- smoother path
- assumes motion is more stable
- may lag behind sharp turns
```

Recommended default values:

```text
process_variance = 1.0
measurement_variance = 25.0
```

This means the assumed GPS measurement noise standard deviation is approximately:

```text
sqrt(25.0) = 5 meters
```

## 15.10 How to choose a visually good GeoLife route

Do not randomly choose any route for the final demo. Select a route with:

```text
- 300-1500 points
- visible turns
- some slow movement or stopping
- no huge timestamp gaps
- not too long for browser rendering
```

Avoid routes that are:

```text
- too short
- almost perfectly straight
- extremely long
- full of missing or irregular timestamps
```

A walking or biking route will probably look better than a high-speed vehicle route because GPS jitter is more visually noticeable when motion is slow.

## 15.11 Final expected result

The final web demo should let the viewer immediately understand this:

```text
The red/orange path is the original noisy GPS trajectory.
The blue/green path is the Kalman-filtered estimate.
The filter keeps the same overall route but reduces small unrealistic jumps.
The charts quantify how much the filter corrected the GPS signal over time.
```

The visual output should not be just a static graph. It should be an interactive, visually pleasant GPS trajectory cleaning dashboard.

---

# 16. Minimal viable feature set

The absolute MVP should contain only this:

```text
1. One preprocessed GeoLife route CSV
2. pykalman-based 2D KalmanFilter wrapper
3. Operation class
4. CLI runner
5. Flask app
6. Browser map with raw vs filtered path
7. One correction-distance chart
8. README and requirements.txt
```

This is realistic in one or two days and should look much more presentable than a plain terminal-only Kalman Filter demo.