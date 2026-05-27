#!/usr/bin/env python3
"""Extract one visually-good route from the GeoLife ZIP into a small CSV.

Scans ``.plt`` trajectories, scores them (walking-paced, with turns, densely
sampled, no big time gaps), and writes the best one to a compact CSV.

Utility script; logs via the standard logging module (no bare print).
"""
from __future__ import annotations

import argparse
import logging
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger("prepare_sample")

FEET_TO_M = 0.3048
EARTH_RADIUS_M = 6_371_000.0
DEFAULT_ZIP = Path("data/raw/Geolife Trajectories 1.3.zip")
DEFAULT_OUTPUT = Path("data/processed/demo_route.csv")


def parse_plt(text: str):
    """Parse a GeoLife ``.plt`` payload into lat/lon/alt(m)/iso-timestamp lists."""
    lats: list[float] = []
    lons: list[float] = []
    alts: list[float] = []
    times: list[str] = []
    for line in text.splitlines()[6:]:  # skip 6 header lines
        parts = line.split(",")
        if len(parts) < 7:
            continue
        try:
            lat = float(parts[0])
            lon = float(parts[1])
            alt_ft = float(parts[3])
        except ValueError:
            continue
        lats.append(lat)
        lons.append(lon)
        alts.append(alt_ft * FEET_TO_M if alt_ft != -777 else np.nan)
        times.append(f"{parts[5]}T{parts[6]}")
    return lats, lons, alts, times


def _haversine_steps(lat, lon) -> np.ndarray:
    lat = np.radians(np.asarray(lat, dtype=float))
    lon = np.radians(np.asarray(lon, dtype=float))
    dlat = np.diff(lat)
    dlon = np.diff(lon)
    a = np.sin(dlat / 2) ** 2 + np.cos(lat[:-1]) * np.cos(lat[1:]) * np.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


@dataclass
class Candidate:
    name: str
    score: float
    num_points: int
    duration_s: float
    avg_speed_mps: float
    tortuosity: float
    path_length_m: float


def evaluate(name: str, lats, lons, times, args) -> Candidate | None:
    """Return a scored Candidate if the route passes all filters, else None."""
    n = len(lats)
    if n < args.min_points or n > args.scan_max_points:
        return None
    t = pd.to_datetime(pd.Series(times), format="ISO8601", errors="coerce")
    if t.isna().any():
        return None
    tsec = (t - t.iloc[0]).dt.total_seconds().to_numpy()
    if not np.all(np.diff(tsec) > 0):
        return None
    if float(np.diff(tsec).max()) > args.max_gap_seconds:
        return None
    duration = float(tsec[-1])
    if duration <= 0:
        return None

    steps = _haversine_steps(lats, lons)
    path_len = float(steps.sum())
    if path_len < args.min_path_length:
        return None
    avg_speed = path_len / duration
    if not (args.min_avg_speed <= avg_speed <= args.max_avg_speed):
        return None

    straight = float(_haversine_steps([lats[0], lats[-1]], [lons[0], lons[-1]])[0])
    tortuosity = path_len / max(straight, 50.0)
    if tortuosity < args.min_tortuosity:
        return None

    score = tortuosity * np.sqrt(n)
    return Candidate(name, float(score), n, duration, avg_speed, tortuosity, path_len)


def select_route(zip_path: Path, args) -> tuple[Candidate, dict]:
    """Scan the ZIP and return the best Candidate plus its parsed columns."""
    best: Candidate | None = None
    best_cols: dict | None = None
    survivors = 0
    scanned = 0
    with zipfile.ZipFile(zip_path) as zf:
        plt_names = sorted(n for n in zf.namelist() if n.endswith(".plt"))
        for name in plt_names:
            if scanned >= args.max_scan or survivors >= args.max_candidates:
                break
            scanned += 1
            lats, lons, alts, times = parse_plt(zf.read(name).decode("ascii", "replace"))
            if len(lats) < args.min_points:
                continue
            cand = evaluate(name, lats, lons, times, args)
            if cand is None:
                continue
            survivors += 1
            if best is None or cand.score > best.score:
                best = cand
                best_cols = {"lat": lats, "lon": lons, "alt": alts, "time": times}
    if best is None or best_cols is None:
        raise SystemExit(
            "No route matched the selection criteria; relax filters via CLI flags."
        )
    logger.info(
        "Selected %s (scanned=%d, survivors=%d): points=%d, duration=%.0fs, "
        "avg_speed=%.2f m/s, tortuosity=%.2f, path=%.0f m",
        best.name,
        scanned,
        survivors,
        best.num_points,
        best.duration_s,
        best.avg_speed_mps,
        best.tortuosity,
        best.path_length_m,
    )
    return best, best_cols


def write_csv(cols: dict, output: Path, max_points: int) -> int:
    limit = min(max_points, len(cols["lat"]))
    frame = pd.DataFrame(
        {
            "timestamp": cols["time"][:limit],
            "latitude": np.round(cols["lat"][:limit], 6),
            "longitude": np.round(cols["lon"][:limit], 6),
            "altitude_m": np.round(cols["alt"][:limit], 1),
        }
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)
    logger.info("Wrote %d points to %s", limit, output)
    return limit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare a GeoLife demo route CSV.")
    parser.add_argument("--raw-zip", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-points", type=int, default=800)
    parser.add_argument("--min-points", type=int, default=300)
    parser.add_argument("--scan-max-points", type=int, default=1500)
    parser.add_argument("--max-gap-seconds", type=float, default=30.0)
    parser.add_argument("--min-avg-speed", type=float, default=0.4)
    parser.add_argument("--max-avg-speed", type=float, default=3.0)
    parser.add_argument("--min-path-length", type=float, default=300.0)
    parser.add_argument("--min-tortuosity", type=float, default=1.15)
    parser.add_argument("--max-scan", type=int, default=8000)
    parser.add_argument("--max-candidates", type=int, default=60)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    if not args.raw_zip.exists():
        logger.error("ZIP not found: %s (run scripts/download_geolife.py first)", args.raw_zip)
        return 1
    _, cols = select_route(args.raw_zip, args)
    write_csv(cols, args.output, args.max_points)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
