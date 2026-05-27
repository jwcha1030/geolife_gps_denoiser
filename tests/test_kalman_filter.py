import numpy as np
import pytest

from kalman_geolife.kalman_filter import KalmanFilter


def _cv_track(n=200, v=2.0, dt=1.0, noise=5.0, seed=0):
    """Constant-velocity ground truth plus Gaussian measurement noise."""
    rng = np.random.default_rng(seed)
    t = np.arange(n) * dt
    true_x = v * t
    true_y = np.zeros(n)
    obs_x = true_x + rng.normal(0, noise, n)
    obs_y = true_y + rng.normal(0, noise, n)
    return t, true_x, true_y, obs_x, obs_y


def _rmse(ax, ay, bx, by):
    return float(np.sqrt(np.mean((np.asarray(ax) - bx) ** 2 + (np.asarray(ay) - by) ** 2)))


def _total_variation(x, y):
    return float(np.sum(np.hypot(np.diff(x), np.diff(y))))


def test_output_keys_and_shapes():
    t, _, _, ox, oy = _cv_track()
    out = KalmanFilter().filter_positions(t, ox, oy)
    for key in (
        "x_filtered_m",
        "y_filtered_m",
        "vx_filtered_mps",
        "vy_filtered_mps",
        "state_covariances",
    ):
        assert key in out
    n = len(t)
    assert out["x_filtered_m"].shape == (n,)
    assert out["y_filtered_m"].shape == (n,)
    assert out["vx_filtered_mps"].shape == (n,)
    assert out["vy_filtered_mps"].shape == (n,)
    assert out["state_covariances"].shape == (n, 4, 4)


def test_no_nan_or_inf():
    t, _, _, ox, oy = _cv_track()
    out = KalmanFilter().filter_positions(t, ox, oy)
    for key in ("x_filtered_m", "y_filtered_m", "vx_filtered_mps", "vy_filtered_mps"):
        assert np.all(np.isfinite(out[key]))


def test_filter_reduces_error_vs_raw():
    t, tx, ty, ox, oy = _cv_track(noise=5.0)
    out = KalmanFilter(process_variance=1.0, measurement_variance=25.0).filter_positions(
        t, ox, oy
    )
    raw_rmse = _rmse(ox, oy, tx, ty)
    filt_rmse = _rmse(out["x_filtered_m"], out["y_filtered_m"], tx, ty)
    assert filt_rmse < raw_rmse


def test_smoother_reduces_error_and_is_no_worse_than_filter():
    t, tx, ty, ox, oy = _cv_track(noise=5.0)
    f = KalmanFilter(use_smoother=False).filter_positions(t, ox, oy)
    s = KalmanFilter(use_smoother=True).filter_positions(t, ox, oy)
    raw_rmse = _rmse(ox, oy, tx, ty)
    f_rmse = _rmse(f["x_filtered_m"], f["y_filtered_m"], tx, ty)
    s_rmse = _rmse(s["x_filtered_m"], s["y_filtered_m"], tx, ty)
    assert s_rmse < raw_rmse
    assert s_rmse <= f_rmse + 1e-6


def test_higher_measurement_variance_is_smoother():
    t, _, _, ox, oy = _cv_track(noise=5.0)
    low = KalmanFilter(measurement_variance=1.0).filter_positions(t, ox, oy)
    high = KalmanFilter(measurement_variance=100.0).filter_positions(t, ox, oy)
    assert _total_variation(high["x_filtered_m"], high["y_filtered_m"]) < _total_variation(
        low["x_filtered_m"], low["y_filtered_m"]
    )


def test_stationary_blob_collapses():
    rng = np.random.default_rng(1)
    n = 100
    t = np.arange(n, dtype=float)
    ox = rng.normal(0, 5, n)
    oy = rng.normal(0, 5, n)
    out = KalmanFilter(measurement_variance=50.0).filter_positions(t, ox, oy)
    raw_spread = float(np.std(ox) + np.std(oy))
    filt_spread = float(np.std(out["x_filtered_m"]) + np.std(out["y_filtered_m"]))
    assert filt_spread < raw_spread


def test_validation_length_mismatch():
    with pytest.raises(ValueError):
        KalmanFilter().filter_positions([0, 1, 2], [0, 1], [0, 1, 2])


def test_validation_too_few_points():
    with pytest.raises(ValueError):
        KalmanFilter().filter_positions([0], [0], [0])


@pytest.mark.parametrize("pv,mv", [(0, 1), (-1, 1), (1, 0), (1, -5)])
def test_validation_bad_variances(pv, mv):
    with pytest.raises(ValueError):
        KalmanFilter(process_variance=pv, measurement_variance=mv)
