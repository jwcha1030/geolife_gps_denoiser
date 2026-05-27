# GeoLife Kalman GPS Denoiser

Reduce noise in a **real GPS trajectory** with a **Kalman filter**, exposed
through both a **command-line tool** and a **Flask web viewer**. Raw GPS points
from the Microsoft GeoLife dataset are treated as noisy observations; a
constant-velocity Kalman filter estimates a smoother hidden path.

![Dashboard](docs/dashboard.png)

## Assignment goal

Use a Kalman filter to remove/reduce noise from a real, open dataset, with a CLI
program and a web viewer, a `KalmanFilter` class and an `Operation` class, running
on Python 3.13 and reachable from another PC by IP. (Not the NASA temperature set.)

## Dataset

**Microsoft GeoLife GPS Trajectories v1.3** — GPS tracks from 182 users
(Apr 2007 – Aug 2012). Download page:
<https://www.microsoft.com/en-us/download/details.aspx?id=52367>

The full ZIP (~298 MB) is **excluded from git/submission**; only one prepared
route (`data/processed/demo_route.csv`) is included. The prepared demo route is
in **Beijing, China** (`39.97°N, 116.42°E`), so OpenStreetMap's background map
tiles may show Chinese place names. The web UI is Korean, but fully Korean map
labels for Beijing require a tile provider that supports Korean-language
rendering. Please cite the GeoLife papers (Zheng et al.) listed on the dataset
page. See `data/README.md` for the `.plt` format and reproduction steps.

## Why a Kalman filter is appropriate

GPS observations carry random error, but between samples a person moves smoothly.
A constant-velocity Kalman filter fuses a motion model with the noisy measurements
to estimate the hidden position (and velocity), removing high-frequency jitter
while preserving the real route.

### State vector

```
state = [x, y, vx, vy]      # local meters; origin = first GPS point
observation = [x, y]        # position only
```

- **Transition**: constant-velocity, time-varying with each sample gap `dt`.
- **measurement_variance** = R (GPS noise; `25` ⇒ σ ≈ 5 m). Higher ⇒ smoother.
- **process_variance** = motion-model flexibility. Higher ⇒ follows turns faster.

## Project structure

```
kalman_filter/
├── app.py                       # Flask web viewer (imports Operation)
├── main.py                      # CLI runner (imports Operation)
├── report.html                  # assignment/build report with Korean dashboard guide
├── docs/dashboard.png           # dashboard screenshot embedded in README/report
├── requirements.txt / environment.yml / pyproject.toml / .env.example
├── data/
│   ├── README.md                # GeoLife format and reproduction notes
│   └── processed/demo_route.csv # one prepared route included
├── scripts/                     # download_geolife.py, prepare_sample.py
├── src/kalman_geolife/
│   ├── kalman_filter.py         # KalmanFilter class (wraps pykalman)
│   ├── operation.py             # Operation class
│   ├── data_loader.py · geo.py · metrics.py · service_logger.py
├── templates/index.html
├── static/  (css, js, vendor/leaflet, vendor/chartjs)
└── tests/                       # 65 tests
```

`data/raw/`, generated filtered CSV/JSON files, caches, and build artifacts are
excluded from the submission ZIP.

## How to Run

This is the same execution flow shown in `report.html`.

```bash
# 1. Environment (note: create the env WITH pip)
conda create -n kalman -c conda-forge python=3.13 pip -y
conda activate kalman
pip install -r requirements.txt
pip install -e .

# 2. Data (one-time)
python scripts/download_geolife.py        # ~298 MB -> data/raw/
python scripts/prepare_sample.py          # -> data/processed/demo_route.csv

# 3. CLI
python main.py --input data/processed/demo_route.csv \
  --process-variance 1.0 --measurement-variance 25.0 \
  --output data/processed/demo_route_filtered.csv

# 4. Web (local)
flask --app app run --host=127.0.0.1 --port=5050     # http://127.0.0.1:5050

# 5. Web (another PC on the LAN)
flask --app app run --host=0.0.0.0 --port=5050
hostname -I                                          # e.g. http://172.18.175.4:5050

# Tests
pytest                                               # 65 passing

# Submission ZIP (exclude the raw 298 MB GeoLife ZIP and generated outputs)
zip -r kalman_geolife_submission.zip . \
  -x ".git/*" ".venv/*" "venv/*" "__pycache__/*" "*.pyc" \
  -x "data/raw/*" "data/external/*" "*.zip" \
  -x "data/processed/*_filtered.csv" "data/processed/*_metrics.json" \
  -x ".pytest_cache/*" "build/*" "dist/*" "*.egg-info/*"
```

## Run Notes

The CLI can also write metrics with `--metrics-json data/processed/demo_metrics.json`.
Optional flags are `--use-smoother` (RTS smoother) and `--inject-noise-m N`
(demo mode). All output goes through Python `logging` (no scattered `print`).

Open <http://127.0.0.1:5050> after starting the local web server. The dashboard
shows the raw vs Kalman-filtered path on a map, metric cards, a correction-distance
chart, a raw-vs-filtered speed chart, an offline local-XY fallback plot, and a
log panel, with sliders for the two variances and toggles for the smoother and
simulated noise.

Open `http://YOUR_PC_IP:5050` from another device on the same network. On Ubuntu
with UFW enabled: `sudo ufw allow 5050/tcp`. Copy `.env.example` to `.env` to set
`HOST`/`PORT`/default parameters without editing code.

## Known limitations

- GeoLife provides **no clean ground-truth** trajectory, so results are reported as
  smoothing / jitter reduction, not true denoising accuracy. The honest framing is
  *observed noisy path → smoother estimated path*, not *wrong path → correct path*.
- Map tiles require internet (OpenStreetMap); the **local XY plot** is the offline
  fallback and uses only the coordinates returned by the API.
- `pykalman` requires a **constant** process covariance, so `Q` is built from the
  median sampling interval while the transition matrix `F` varies per step.

## Required classes (assignment)

- **`KalmanFilter`** — `src/kalman_geolife/kalman_filter.py`, a wrapper around
  `pykalman` (not a from-scratch reimplementation).
- **`Operation`** — `src/kalman_geolife/operation.py`, with
  `initialization()` / `operation()` / `destroy()`; imported and called by both
  `app.py` and `main.py`.
