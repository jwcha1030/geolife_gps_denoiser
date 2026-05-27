#!/usr/bin/env python3
"""Flask web viewer for the GeoLife Kalman GPS denoiser.

Imports and calls :class:`Operation`; it does not duplicate filtering logic.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from kalman_geolife.operation import Operation

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = Path(os.getenv("PROCESSED_DIR", BASE_DIR / "data" / "processed"))
DEFAULT_ROUTE = os.getenv("DEFAULT_ROUTE", "demo_route.csv")
DEFAULT_PROCESS_VARIANCE = float(os.getenv("PROCESS_VARIANCE", "1.0"))
DEFAULT_MEASUREMENT_VARIANCE = float(os.getenv("MEASUREMENT_VARIANCE", "25.0"))

app = Flask(__name__)

# A single Operation is reused across requests: it holds no per-request mutable
# state (each operation() call builds its own filter), so this is concurrency-safe.
_operation = Operation()
_operation.initialization()


def _list_routes() -> list[str]:
    # Only source routes; exclude CLI-generated outputs (different schema).
    return sorted(
        p.name
        for p in PROCESSED_DIR.glob("*.csv")
        if not p.name.endswith("_filtered.csv")
    )


def _resolve_route(name: str) -> Path:
    """Resolve a bare CSV filename inside PROCESSED_DIR; reject path traversal."""
    if not name or "/" in name or "\\" in name or name.startswith("."):
        raise ValueError(f"invalid route name: {name!r}")
    if not name.endswith(".csv"):
        raise ValueError("route must be a .csv file")
    path = PROCESSED_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"route not found: {name}")
    return path


def _parse_bool(value, default: bool = False) -> bool:
    if value is None:
        return default
    return str(value).lower() in ("1", "true", "yes", "on")


@app.get("/")
def index():
    return render_template(
        "index.html",
        routes=_list_routes(),
        default_route=DEFAULT_ROUTE,
        default_process_variance=DEFAULT_PROCESS_VARIANCE,
        default_measurement_variance=DEFAULT_MEASUREMENT_VARIANCE,
    )


@app.get("/api/routes")
def api_routes():
    return jsonify({"routes": _list_routes()})


@app.get("/api/run")
def api_run():
    try:
        route_path = _resolve_route(request.args.get("route", DEFAULT_ROUTE))
        process_variance = float(
            request.args.get("process_variance", DEFAULT_PROCESS_VARIANCE)
        )
        measurement_variance = float(
            request.args.get("measurement_variance", DEFAULT_MEASUREMENT_VARIANCE)
        )
        use_smoother = _parse_bool(request.args.get("use_smoother"))
        inject_noise_m = float(request.args.get("inject_noise_m", 0.0))
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except (ValueError, TypeError) as exc:
        return jsonify({"error": f"bad parameters: {exc}"}), 400

    try:
        result = _operation.operation(
            route_csv=str(route_path),
            process_variance=process_variance,
            measurement_variance=measurement_variance,
            use_smoother=use_smoother,
            inject_noise_m=inject_noise_m,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5050"))
    app.run(host=host, port=port, debug=False)
