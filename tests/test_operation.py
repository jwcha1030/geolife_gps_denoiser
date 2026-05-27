import json
from pathlib import Path

import pytest

from kalman_geolife.operation import Operation

FIXTURE = str(Path(__file__).parent / "fixtures" / "synthetic_route.csv")


def _run(**kwargs):
    op = Operation(config={"seed": 0})
    op.initialization()
    try:
        return op.operation(
            route_csv=FIXTURE,
            process_variance=kwargs.get("process_variance", 1.0),
            measurement_variance=kwargs.get("measurement_variance", 25.0),
            use_smoother=kwargs.get("use_smoother", False),
            inject_noise_m=kwargs.get("inject_noise_m", 0.0),
        )
    finally:
        op.destroy()


def test_operation_requires_initialization():
    op = Operation()
    with pytest.raises(RuntimeError, match="initialization"):
        op.operation(FIXTURE, 1.0, 25.0)


def test_result_schema_and_lengths():
    res = _run()
    assert set(res) == {"meta", "raw", "filtered", "series", "metrics", "logs"}
    n = res["meta"]["num_points"]
    assert n == 120
    assert len(res["raw"]) == n
    assert len(res["filtered"]) == n
    for key in ("time_seconds", "correction_m", "raw_speed_mps", "filtered_speed_mps"):
        assert len(res["series"][key]) == n
    assert res["raw"][0].keys() == {"timestamp", "lat", "lon"}
    assert res["meta"]["dataset"] == "GeoLife GPS Trajectories"
    assert res["meta"]["route_name"] == "synthetic_route.csv"
    assert res["logs"]  # non-empty log list


def test_result_is_json_serializable():
    res = _run()
    text = json.dumps(res)
    assert isinstance(text, str) and len(text) > 0


def test_metrics_present_and_sane():
    res = _run()
    m = res["metrics"]
    assert m["raw_path_length_m"] > 0
    assert m["max_correction_m"] >= m["average_correction_m"] >= 0
    # noisy synthetic route: filtered path should be shorter and jitter reduced
    assert m["filtered_path_length_m"] < m["raw_path_length_m"]
    assert m["jitter_reduction_percent"] > 0


def test_smoother_runs():
    res = _run(use_smoother=True)
    assert res["meta"]["use_smoother"] is True
    assert len(res["filtered"]) == res["meta"]["num_points"]


def test_noise_injection_increases_correction():
    base = _run(inject_noise_m=0.0)
    noisy = _run(inject_noise_m=25.0)
    assert (
        noisy["metrics"]["average_correction_m"]
        > base["metrics"]["average_correction_m"]
    )
    assert noisy["meta"]["inject_noise_m"] == 25.0


def test_negative_noise_raises():
    op = Operation()
    op.initialization()
    with pytest.raises(ValueError, match="inject_noise_m"):
        op.operation(FIXTURE, 1.0, 25.0, inject_noise_m=-1.0)


def test_bad_variance_propagates():
    op = Operation()
    op.initialization()
    with pytest.raises(ValueError):
        op.operation(FIXTURE, 0.0, 25.0)
