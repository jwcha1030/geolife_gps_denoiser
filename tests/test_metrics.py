import numpy as np

from kalman_geolife import metrics


def test_correction_distances_known():
    corr = metrics.correction_distances([0, 0], [0, 0], [3, 0], [4, 0])
    assert np.allclose(corr, [5.0, 0.0])


def test_step_speeds_constant_velocity():
    t = np.arange(10, dtype=float)  # dt = 1s
    x = 2.0 * t  # 2 m/s
    y = np.zeros(10)
    speeds = metrics.step_speeds(x, y, t)
    assert np.allclose(speeds, 2.0)


def test_step_speeds_single_point_zero():
    assert np.allclose(metrics.step_speeds([0.0], [0.0], [0.0]), [0.0])


def test_speed_magnitude():
    assert np.allclose(metrics.speed_magnitude([3.0], [4.0]), [5.0])


def test_jitter_zero_for_straight_line():
    x = np.arange(10, dtype=float)
    y = 2.0 * x  # perfectly collinear -> second difference is zero
    assert metrics.jitter_reduction_percent(x, y, x, y) == 0.0


def test_jitter_reduction_positive_when_filtered_is_smoother():
    rng = np.random.default_rng(0)
    n = 100
    base = np.linspace(0, 100, n)
    raw_x = base + rng.normal(0, 3, n)
    raw_y = rng.normal(0, 3, n)
    filt_x = base  # perfectly smooth
    filt_y = np.zeros(n)
    pct = metrics.jitter_reduction_percent(raw_x, raw_y, filt_x, filt_y)
    assert pct > 50.0


def test_compute_metrics_keys_and_bounds():
    rng = np.random.default_rng(1)
    n = 50
    raw_x = np.linspace(0, 100, n) + rng.normal(0, 2, n)
    raw_y = rng.normal(0, 2, n)
    filt_x = np.linspace(0, 100, n)
    filt_y = np.zeros(n)
    m = metrics.compute_metrics(raw_x, raw_y, filt_x, filt_y)
    for key in (
        "raw_path_length_m",
        "filtered_path_length_m",
        "average_correction_m",
        "max_correction_m",
        "jitter_reduction_percent",
    ):
        assert key in m
    assert m["raw_path_length_m"] >= 0
    assert m["filtered_path_length_m"] >= 0
    assert m["max_correction_m"] >= m["average_correction_m"] >= 0
    # smooth filtered path should be shorter than the jittery raw path
    assert m["filtered_path_length_m"] < m["raw_path_length_m"]
