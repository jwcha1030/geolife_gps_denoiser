"""KalmanFilter: a thin wrapper around :mod:`pykalman` for 2D GPS smoothing.

Constant-velocity model with state ``[x, y, vx, vy]`` in local meters, observing
position ``[x, y]``. GPS sample gaps vary, so the transition matrix is
time-varying (shape ``[n_timesteps-1, 4, 4]``, where entry ``t`` is the
transition from sample ``t`` to ``t+1``). pykalman requires the process and
observation covariances to be constant, so those are built from a representative
(median) sampling interval.
"""
from __future__ import annotations

import numpy as np
from pykalman import KalmanFilter as PyKalmanFilter


class KalmanFilter:
    """Configure and run a constant-velocity Kalman filter over a GPS track."""

    def __init__(
        self,
        process_variance: float = 1.0,
        measurement_variance: float = 25.0,
        use_smoother: bool = False,
    ) -> None:
        if process_variance <= 0:
            raise ValueError("process_variance must be > 0")
        if measurement_variance <= 0:
            raise ValueError("measurement_variance must be > 0")
        self.process_variance = float(process_variance)
        self.measurement_variance = float(measurement_variance)
        self.use_smoother = bool(use_smoother)

    @staticmethod
    def _step_dts(timestamps) -> np.ndarray:
        """Per-step dt (seconds), length n-1, clamped strictly positive."""
        t = np.asarray(timestamps, dtype=float)
        dt = np.diff(t)
        return np.where(dt > 0, dt, 1e-3)

    @staticmethod
    def _transition_matrices(dts: np.ndarray) -> np.ndarray:
        """Time-varying CV transition matrices, shape ``[len(dts), 4, 4]``."""
        f = np.tile(np.eye(4), (dts.shape[0], 1, 1))
        f[:, 0, 2] = dts
        f[:, 1, 3] = dts
        return f

    def _process_covariance(self, dt: float) -> np.ndarray:
        """Discrete white-noise-acceleration Q at nominal dt, scaled by variance.

        Arranged for state order ``[x, y, vx, vy]`` (x-vx and y-vy blocks).
        """
        dt2 = dt * dt
        dt3 = dt2 * dt
        dt4 = dt3 * dt
        q = np.zeros((4, 4))
        # x - vx block (indices 0, 2)
        q[0, 0] = dt4 / 4.0
        q[0, 2] = q[2, 0] = dt3 / 2.0
        q[2, 2] = dt2
        # y - vy block (indices 1, 3)
        q[1, 1] = dt4 / 4.0
        q[1, 3] = q[3, 1] = dt3 / 2.0
        q[3, 3] = dt2
        return self.process_variance * q

    def filter_positions(self, timestamps, x_m, y_m) -> dict:
        """Run the filter (or smoother) over position observations in meters.

        Returns a dict with filtered positions/velocities and state covariances.
        """
        x_m = np.asarray(x_m, dtype=float)
        y_m = np.asarray(y_m, dtype=float)
        n = x_m.shape[0]
        if not (n == y_m.shape[0] == len(timestamps)):
            raise ValueError("timestamps, x_m, y_m must have equal length")
        if n < 2:
            raise ValueError("need at least 2 points to filter")

        dts = self._step_dts(timestamps)
        dt_nominal = float(np.median(dts))

        transition_matrices = self._transition_matrices(dts)  # [n-1, 4, 4]
        observation_matrix = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])
        process_cov = self._process_covariance(dt_nominal)
        observation_cov = self.measurement_variance * np.eye(2)

        vx0 = (x_m[1] - x_m[0]) / dts[0]
        vy0 = (y_m[1] - y_m[0]) / dts[0]
        initial_state_mean = np.array([x_m[0], y_m[0], vx0, vy0])
        initial_state_covariance = np.diag(
            [
                self.measurement_variance,
                self.measurement_variance,
                (abs(vx0) + 1.0) ** 2,
                (abs(vy0) + 1.0) ** 2,
            ]
        )

        observations = np.column_stack([x_m, y_m])  # [n, 2]

        kf = PyKalmanFilter(
            transition_matrices=transition_matrices,
            observation_matrices=observation_matrix,
            transition_covariance=process_cov,
            observation_covariance=observation_cov,
            initial_state_mean=initial_state_mean,
            initial_state_covariance=initial_state_covariance,
            n_dim_state=4,
            n_dim_obs=2,
        )

        if self.use_smoother:
            means, covariances = kf.smooth(observations)
        else:
            means, covariances = kf.filter(observations)

        return {
            "x_filtered_m": means[:, 0],
            "y_filtered_m": means[:, 1],
            "vx_filtered_mps": means[:, 2],
            "vy_filtered_mps": means[:, 3],
            "state_covariances": covariances,
        }
