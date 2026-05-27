# Data

## Source
Microsoft **GeoLife GPS Trajectories** (v1.3). Download page:
https://www.microsoft.com/en-us/download/details.aspx?id=52367

GPS trajectories collected from 182 users (Apr 2007 – Aug 2012), stored as
timestamped latitude / longitude / altitude points in `.plt` files.

## Layout
- `raw/` — the downloaded ZIP and any extracted contents (**gitignored**, ~300 MB).
- `processed/demo_route.csv` — one prepared route used by the app/CLI (small, committed).

## `.plt` format
Each `.plt` has **6 header lines**, then comma-separated rows:
`latitude, longitude, 0, altitude_feet, days_since_1899-12-30, date, time`
(altitude `-777` means invalid; altitude is converted feet→meters in preparation).

## Reproduce
```bash
python scripts/download_geolife.py
python scripts/prepare_sample.py --max-points 800
```

## Citation
Please cite the GeoLife papers listed on the dataset page (Zheng et al.,
"GeoLife: A Collaborative Social Networking Service...", and related works).

## Limitation
GeoLife provides **no clean ground-truth** trajectory, so this project reports
smoothing / jitter-reduction metrics, not true denoising accuracy.
