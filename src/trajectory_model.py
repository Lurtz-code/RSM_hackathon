"""Trajectory model — interpoliert Drohnen-Waypoints mit CubicSpline."""

from __future__ import annotations

import numpy as np
from scipy.interpolate import CubicSpline


def evaluate_trajectory(
    waypoint_times_s: np.ndarray,
    waypoint_positions_m: np.ndarray,
    sample_times_s: np.ndarray,
) -> np.ndarray:
    """
    Interpoliert Drohnen-Positionen für jeden Sample-Zeitpunkt mittels CubicSpline.

    Parameters
    ----------
    waypoint_times_s : (M,) float
        Zeiten der Waypoints in Sekunden.
    waypoint_positions_m : (M, 3) float
        [x_east, y_north, z_up] pro Waypoint.
    sample_times_s : (N,) float
        Abtastzeitpunkte.

    Returns
    -------
    trajectory_positions : (N, 3) float
       Positionen für jeden Sample-Zeitpunkt.
    """
    spline_x = CubicSpline(waypoint_times_s, waypoint_positions_m[:, 0])
    spline_y = CubicSpline(waypoint_times_s, waypoint_positions_m[:, 1])
    spline_z = CubicSpline(waypoint_times_s, waypoint_positions_m[:, 2])

    x = spline_x(sample_times_s)
    y = spline_y(sample_times_s)
    z = spline_z(sample_times_s)

    trajectory_positions = np.column_stack([x, y, z]).astype(np.float64)
    return trajectory_positions


def validate_post_spline(trajectory_positions: np.ndarray) -> np.ndarray:
    """
    Prüft nach der Spline-Interpolation, dass alle Höhen > 0 bleiben.

    Raises ValueError wenn nicht.
    
    Returns
    -------
    trajectory_positions : (N, 3) float — unverändert bei Erfolg
    """
    if not np.all(trajectory_positions[:, 2] > 0.0):
        raise ValueError(
            "Invalid trajectory: interpolated drone altitude must remain positive "
            f"(min z={trajectory_positions[:, 2].min():.4f} m at sample indices "
            f"{np.where(trajectory_positions[:, 2] <= 0)[0][:10]})"
        )
    return trajectory_positions
