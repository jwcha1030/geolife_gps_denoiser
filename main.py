#!/usr/bin/env python3
"""CLI runner for the GeoLife Kalman GPS denoiser.

Runs the same :class:`Operation` the web app uses, then writes a filtered CSV
and/or a metrics JSON. All output goes through logging (no bare ``print``).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from kalman_geolife import service_logger as slog
from kalman_geolife.operation import Operation


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def build_parser() -> argparse.ArgumentParser:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Kalman-filter a GPS route CSV.")
    parser.add_argument("--input", required=True, help="route CSV path")
    parser.add_argument(
        "--process-variance", type=float, default=_env_float("PROCESS_VARIANCE", 1.0)
    )
    parser.add_argument(
        "--measurement-variance",
        type=float,
        default=_env_float("MEASUREMENT_VARIANCE", 25.0),
    )
    parser.add_argument("--use-smoother", action="store_true")
    parser.add_argument("--inject-noise-m", type=float, default=0.0)
    parser.add_argument("--output", type=Path, default=None, help="filtered CSV path")
    parser.add_argument(
        "--metrics-json", type=Path, default=None, help="metrics JSON path"
    )
    return parser


def write_filtered_csv(result: dict, output: Path) -> None:
    rows = [
        {
            "timestamp": filt["timestamp"],
            "raw_lat": raw["lat"],
            "raw_lon": raw["lon"],
            "filtered_lat": filt["lat"],
            "filtered_lon": filt["lon"],
            "time_seconds": tsec,
            "correction_m": corr,
        }
        for raw, filt, tsec, corr in zip(
            result["raw"],
            result["filtered"],
            result["series"]["time_seconds"],
            result["series"]["correction_m"],
        )
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output, index=False)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    slog.setup_logging()

    operation = Operation()
    operation.initialization()
    try:
        result = operation.operation(
            route_csv=args.input,
            process_variance=args.process_variance,
            measurement_variance=args.measurement_variance,
            use_smoother=args.use_smoother,
            inject_noise_m=args.inject_noise_m,
        )
    finally:
        operation.destroy()

    if args.output:
        write_filtered_csv(result, args.output)
        slog.logger.info("Saved filtered CSV: %s", args.output)
    if args.metrics_json:
        args.metrics_json.parent.mkdir(parents=True, exist_ok=True)
        args.metrics_json.write_text(
            json.dumps({"meta": result["meta"], "metrics": result["metrics"]}, indent=2)
        )
        slog.logger.info("Saved metrics JSON: %s", args.metrics_json)

    m = result["metrics"]
    slog.logger.info(
        "Done: %d points | raw %.1f m -> filtered %.1f m | jitter -%.1f%%",
        result["meta"]["num_points"],
        m["raw_path_length_m"],
        m["filtered_path_length_m"],
        m["jitter_reduction_percent"],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
