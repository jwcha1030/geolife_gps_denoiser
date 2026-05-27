"""Load and validate a prepared route CSV.

Expected schema: ``timestamp, latitude, longitude[, altitude_m]``.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ("timestamp", "latitude", "longitude")


@dataclass
class RouteData:
    """A loaded, chronologically ordered GPS route."""

    timestamps: list[str]  # ISO 8601 strings, for display/output
    time_seconds: np.ndarray  # seconds since the first sample
    latitude: np.ndarray
    longitude: np.ndarray
    altitude_m: np.ndarray | None

    def __len__(self) -> int:
        return int(self.time_seconds.shape[0])


def load_route(csv_path) -> RouteData:
    """Read a route CSV into a validated :class:`RouteData`."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Route CSV not found: {path}")

    frame = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in frame.columns]
    if missing:
        raise ValueError(f"Route CSV missing columns: {missing}")

    frame = frame.dropna(subset=list(REQUIRED_COLUMNS)).reset_index(drop=True)
    if len(frame) < 2:
        raise ValueError("Route must contain at least 2 valid points")

    times = pd.to_datetime(frame["timestamp"], format="ISO8601", errors="coerce")
    if times.isna().any():
        raise ValueError("Route contains unparseable timestamps")

    order = np.argsort(times.values)
    times = times.iloc[order].reset_index(drop=True)
    frame = frame.iloc[order].reset_index(drop=True)

    time_seconds = (times - times.iloc[0]).dt.total_seconds().to_numpy(dtype=float)
    altitude = (
        frame["altitude_m"].to_numpy(dtype=float)
        if "altitude_m" in frame.columns
        else None
    )

    return RouteData(
        timestamps=[t.isoformat() for t in times],
        time_seconds=time_seconds,
        latitude=frame["latitude"].to_numpy(dtype=float),
        longitude=frame["longitude"].to_numpy(dtype=float),
        altitude_m=altitude,
    )
