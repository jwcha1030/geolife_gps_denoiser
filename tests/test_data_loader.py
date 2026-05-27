import numpy as np
import pytest

from kalman_geolife.data_loader import load_route

CSV = (
    "timestamp,latitude,longitude,altitude_m\n"
    "2008-10-23T02:53:04,39.984702,116.318417,150.0\n"
    "2008-10-23T02:53:10,39.984683,116.318450,150.0\n"
    "2008-10-23T02:53:15,39.984686,116.318417,151.0\n"
)


def _write(tmp_path, text, name="route.csv"):
    p = tmp_path / name
    p.write_text(text)
    return p


def test_load_basic(tmp_path):
    route = load_route(_write(tmp_path, CSV))
    assert len(route) == 3
    assert route.time_seconds[0] == 0.0
    assert route.time_seconds[1] == 6.0
    assert route.time_seconds[2] == 11.0
    assert route.latitude.shape == (3,)
    assert route.altitude_m is not None
    assert route.timestamps[0].startswith("2008-10-23T02:53:04")


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_route(tmp_path / "nope.csv")


def test_missing_columns(tmp_path):
    bad = "timestamp,lat,lon\n2008-10-23T02:53:04,1,2\n"
    with pytest.raises(ValueError, match="missing columns"):
        load_route(_write(tmp_path, bad))


def test_too_few_points(tmp_path):
    one = "timestamp,latitude,longitude\n2008-10-23T02:53:04,39.98,116.31\n"
    with pytest.raises(ValueError, match="at least 2"):
        load_route(_write(tmp_path, one))


def test_unparseable_timestamp(tmp_path):
    bad = (
        "timestamp,latitude,longitude\n"
        "not-a-date,39.98,116.31\n"
        "also-bad,39.99,116.32\n"
    )
    with pytest.raises(ValueError, match="unparseable timestamps"):
        load_route(_write(tmp_path, bad))


def test_rows_sorted_chronologically(tmp_path):
    unsorted = (
        "timestamp,latitude,longitude\n"
        "2008-10-23T02:53:20,39.99,116.33\n"
        "2008-10-23T02:53:04,39.98,116.31\n"
        "2008-10-23T02:53:10,39.985,116.32\n"
    )
    route = load_route(_write(tmp_path, unsorted))
    assert np.all(np.diff(route.time_seconds) > 0)
    assert route.latitude[0] == 39.98


def test_altitude_optional(tmp_path):
    no_alt = (
        "timestamp,latitude,longitude\n"
        "2008-10-23T02:53:04,39.98,116.31\n"
        "2008-10-23T02:53:10,39.99,116.32\n"
    )
    route = load_route(_write(tmp_path, no_alt))
    assert route.altitude_m is None
