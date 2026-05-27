from pathlib import Path

import pytest

from kalman_geolife.operation import Operation

DEMO = Path(__file__).resolve().parents[1] / "data" / "processed" / "demo_route.csv"


@pytest.mark.skipif(not DEMO.exists(), reason="demo_route.csv not prepared")
def test_demo_route_end_to_end():
    op = Operation()
    op.initialization()
    try:
        res = op.operation(str(DEMO), process_variance=1.0, measurement_variance=25.0)
    finally:
        op.destroy()

    n = res["meta"]["num_points"]
    assert n >= 300
    assert len(res["raw"]) == n == len(res["filtered"])
    for series in res["series"].values():
        assert len(series) == n

    m = res["metrics"]
    assert m["filtered_path_length_m"] < m["raw_path_length_m"]
    assert 0.0 <= m["jitter_reduction_percent"] <= 100.0
    assert all(
        -90 <= p["lat"] <= 90 and -180 <= p["lon"] <= 180 for p in res["filtered"]
    )
