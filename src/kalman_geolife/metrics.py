"""Trajectory comparison metrics: corrections, path lengths, speeds, jitter.

All inputs are in local meters (see :mod:`kalman_geolife.geo`).
"""
from __future__ import annotations

import numpy as np

from kalman_geolife.geo import path_length


def correction_distances(raw_x, raw_y, filt_x, filt_y) -> np.ndarray:
    """Per-sample distance (meters) between raw and filtered position."""
    return np.hypot(
        np.asarray(raw_x, dtype=float) - np.asarray(filt_x, dtype=float),
        np.asarray(raw_y, dtype=float) - np.asarray(filt_y, dtype=float),
    )


def step_speeds(x, y, time_seconds) -> np.ndarray:
    """Speed (m/s) from successive positions; index 0 mirrors index 1."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    t = np.asarray(time_seconds, dtype=float)
    n = x.shape[0]
    speeds = np.zeros(n)
    if n < 2:
        return speeds
    dt = np.diff(t)
    dt = np.where(dt > 0, dt, np.nan)
    seg = np.hypot(np.diff(x), np.diff(y)) / dt
    speeds[1:] = np.nan_to_num(seg, nan=0.0)
    speeds[0] = speeds[1]
    return speeds


def speed_magnitude(vx, vy) -> np.ndarray:
    """Speed (m/s) from velocity components."""
    return np.hypot(np.asarray(vx, dtype=float), np.asarray(vy, dtype=float))


def _jitter(x, y) -> float:
    """Mean magnitude of the second difference of positions (shake proxy)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.shape[0] < 3:
        return 0.0
    return float(np.mean(np.hypot(np.diff(x, 2), np.diff(y, 2))))


def jitter_reduction_percent(raw_x, raw_y, filt_x, filt_y) -> float:
    """Percentage reduction in high-frequency jitter from raw to filtered."""
    raw_j = _jitter(raw_x, raw_y)
    filt_j = _jitter(filt_x, filt_y)
    if raw_j <= 0.0:
        return 0.0
    return float((raw_j - filt_j) / raw_j * 100.0)


def compute_metrics(raw_x, raw_y, filt_x, filt_y) -> dict:
    """Summary metrics comparing the raw and filtered trajectories."""
    corr = correction_distances(raw_x, raw_y, filt_x, filt_y)
    return {
        "raw_path_length_m": path_length(raw_x, raw_y),
        "filtered_path_length_m": path_length(filt_x, filt_y),
        "average_correction_m": float(np.mean(corr)),
        "max_correction_m": float(np.max(corr)),
        "jitter_reduction_percent": jitter_reduction_percent(raw_x, raw_y, filt_x, filt_y),
    }
