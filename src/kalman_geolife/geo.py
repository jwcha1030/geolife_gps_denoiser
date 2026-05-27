"""Geographic helpers: lat/lon <-> local metric XY, haversine, path length.

The Kalman filter works in local meters. We use an equirectangular projection
about a reference point (the route's first sample), which is accurate enough for
the short distances spanned by a single GeoLife trajectory.
"""
from __future__ import annotations

import numpy as np

EARTH_RADIUS_M = 6_371_000.0


def latlon_to_xy(lat, lon, lat0: float, lon0: float):
    """Project lat/lon (degrees) to local meters about reference ``(lat0, lon0)``.

    Returns ``(x, y)`` arrays where x is east-west and y is north-south.
    """
    lat = np.asarray(lat, dtype=float)
    lon = np.asarray(lon, dtype=float)
    cos_lat0 = np.cos(np.radians(lat0))
    x = EARTH_RADIUS_M * np.radians(lon - lon0) * cos_lat0
    y = EARTH_RADIUS_M * np.radians(lat - lat0)
    return x, y


def xy_to_latlon(x, y, lat0: float, lon0: float):
    """Inverse of :func:`latlon_to_xy` (exact round-trip up to float precision)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    cos_lat0 = np.cos(np.radians(lat0))
    lat = lat0 + np.degrees(y / EARTH_RADIUS_M)
    lon = lon0 + np.degrees(x / (EARTH_RADIUS_M * cos_lat0))
    return lat, lon


def haversine_distance(lat1, lon1, lat2, lon2):
    """Great-circle distance in meters between two points (scalars or arrays)."""
    lat1, lon1, lat2, lon2 = (
        np.radians(np.asarray(v, dtype=float)) for v in (lat1, lon1, lat2, lon2)
    )
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


def path_length(x, y) -> float:
    """Total length (meters) of a polyline given local XY arrays."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size < 2:
        return 0.0
    return float(np.sum(np.hypot(np.diff(x), np.diff(y))))
