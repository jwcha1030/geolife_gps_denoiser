#!/usr/bin/env python3
"""Download the Microsoft GeoLife GPS Trajectories dataset ZIP.

Utility script: logs via the standard logging module (no bare print).
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import requests

logger = logging.getLogger("download_geolife")

DEFAULT_URL = (
    "https://download.microsoft.com/download/f/4/8/"
    "f4894aa5-fdbc-481e-9285-d5f8c4c4f039/Geolife%20Trajectories%201.3.zip"
)
EXPECTED_BYTES = 313_164_406
DEFAULT_DEST = Path("data/raw/Geolife Trajectories 1.3.zip")
MANUAL_PAGE = "https://www.microsoft.com/en-us/download/details.aspx?id=52367"
CHUNK = 1 << 20  # 1 MiB


def download(url: str, dest: Path, expected_bytes: int = EXPECTED_BYTES) -> Path:
    """Stream the dataset ZIP to *dest*, skipping if already present at the right size."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size == expected_bytes:
        logger.info("Already downloaded (%d bytes): %s", expected_bytes, dest)
        return dest
    if dest.exists():
        logger.warning(
            "Existing file size %d != expected %d; re-downloading.",
            dest.stat().st_size,
            expected_bytes,
        )

    tmp = dest.with_suffix(dest.suffix + ".part")
    logger.info("Downloading GeoLife dataset from %s", url)
    try:
        with requests.get(url, stream=True, timeout=60) as response:
            response.raise_for_status()
            total = int(response.headers.get("Content-Length", 0)) or expected_bytes
            done = 0
            last_pct = -1
            with open(tmp, "wb") as fh:
                for chunk in response.iter_content(chunk_size=CHUNK):
                    if not chunk:
                        continue
                    fh.write(chunk)
                    done += len(chunk)
                    pct = int(done * 100 / total) if total else 0
                    if pct != last_pct and pct % 5 == 0:
                        logger.info("  %3d%%  (%d / %d bytes)", pct, done, total)
                        last_pct = pct
    except requests.RequestException as exc:
        logger.error("Download failed: %s", exc)
        logger.error(
            "Download manually from %s and place the ZIP at %s", MANUAL_PAGE, dest
        )
        raise SystemExit(1) from exc

    tmp.replace(dest)
    size = dest.stat().st_size
    logger.info("Saved %s (%d bytes)", dest, size)
    if size != expected_bytes:
        logger.warning(
            "Downloaded size %d != expected %d (URL may have changed).",
            size,
            expected_bytes,
        )
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download GeoLife GPS Trajectories ZIP.")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--dest", type=Path, default=DEFAULT_DEST)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    download(args.url, args.dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
