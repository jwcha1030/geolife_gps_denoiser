"""Operation: orchestrates the full GPS denoising pipeline.

Both the CLI (``main.py``) and the web app (``app.py``) construct an
``Operation``, call :meth:`initialization`, then :meth:`operation` to obtain a
web-ready result dict, and finally :meth:`destroy`.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from kalman_geolife import metrics as metrics_mod
from kalman_geolife import service_logger as slog
from kalman_geolife.data_loader import load_route
from kalman_geolife.geo import latlon_to_xy, xy_to_latlon
from kalman_geolife.kalman_filter import KalmanFilter

DEFAULT_CONFIG = {
    "dataset_name": "GeoLife GPS Trajectories",
    "seed": None,  # seed for optional noise injection (None = nondeterministic)
}


class Operation:
    """Load a route, run the Kalman filter, and assemble a JSON-ready result."""

    def __init__(self, config: dict | None = None) -> None:
        self.config = {**DEFAULT_CONFIG, **(config or {})}
        self._initialized = False

    def initialization(self) -> None:
        slog.setup_logging()
        self._initialized = True
        slog.logger.info(
            "Operation initialized (dataset=%s)", self.config["dataset_name"]
        )

    def operation(
        self,
        route_csv: str,
        process_variance: float,
        measurement_variance: float,
        use_smoother: bool = False,
        inject_noise_m: float = 0.0,
    ) -> dict:
        if not self._initialized:
            raise RuntimeError("initialization() must be called before operation()")
        if inject_noise_m < 0:
            raise ValueError("inject_noise_m must be >= 0")

        web_logs: list[str] = []
        route = load_route(route_csv)
        n = len(route)
        slog.log_info(f"Loaded {n} GPS points from {Path(route_csv).name}", web_logs)

        lat0, lon0 = float(route.latitude[0]), float(route.longitude[0])
        x, y = latlon_to_xy(route.latitude, route.longitude, lat0, lon0)
        slog.log_info("Converted lat/lon to local meter coordinates", web_logs)

        if inject_noise_m > 0:
            rng = np.random.default_rng(self.config.get("seed"))
            x = x + rng.normal(0.0, inject_noise_m, n)
            y = y + rng.normal(0.0, inject_noise_m, n)
            slog.log_info(
                f"Injected synthetic GPS noise (sigma={inject_noise_m} m) [demo mode]",
                web_logs,
            )

        kalman = KalmanFilter(
            process_variance=process_variance,
            measurement_variance=measurement_variance,
            use_smoother=use_smoother,
        )
        result = kalman.filter_positions(route.time_seconds, x, y)
        mode = "smoother" if use_smoother else "filter"
        slog.log_info(
            f"Ran Kalman {mode} (process_variance={process_variance}, "
            f"measurement_variance={measurement_variance})",
            web_logs,
        )

        filt_x, filt_y = result["x_filtered_m"], result["y_filtered_m"]
        raw_lat, raw_lon = xy_to_latlon(x, y, lat0, lon0)
        filt_lat, filt_lon = xy_to_latlon(filt_x, filt_y, lat0, lon0)

        correction = metrics_mod.correction_distances(x, y, filt_x, filt_y)
        raw_speed = metrics_mod.step_speeds(x, y, route.time_seconds)
        filt_speed = metrics_mod.speed_magnitude(
            result["vx_filtered_mps"], result["vy_filtered_mps"]
        )
        summary = metrics_mod.compute_metrics(x, y, filt_x, filt_y)
        slog.log_info("Computed metrics and assembled response", web_logs)

        timestamps = route.timestamps
        return {
            "meta": {
                "dataset": self.config["dataset_name"],
                "route_name": Path(route_csv).name,
                "num_points": n,
                "duration_seconds": float(
                    route.time_seconds[-1] - route.time_seconds[0]
                ),
                "process_variance": float(process_variance),
                "measurement_variance": float(measurement_variance),
                "use_smoother": bool(use_smoother),
                "inject_noise_m": float(inject_noise_m),
            },
            "raw": [
                {"timestamp": timestamps[i], "lat": float(raw_lat[i]), "lon": float(raw_lon[i])}
                for i in range(n)
            ],
            "filtered": [
                {"timestamp": timestamps[i], "lat": float(filt_lat[i]), "lon": float(filt_lon[i])}
                for i in range(n)
            ],
            "series": {
                "time_seconds": [float(v) for v in route.time_seconds],
                "correction_m": [float(v) for v in correction],
                "raw_speed_mps": [float(v) for v in raw_speed],
                "filtered_speed_mps": [float(v) for v in filt_speed],
            },
            "metrics": summary,
            "logs": web_logs,
        }

    def destroy(self) -> None:
        self._initialized = False
        slog.logger.info("Operation destroyed")
