"""Geometry module — verarbeitet Antennenarray und Geometrie-Berechnungen."""

from __future__ import annotations

import numpy as np


def antennas_to_array(antennas: list[list[float]]) -> np.ndarray:
    """Konvertiert Antennenliste in NumPy-Array.

    Parameters
    ----------
    antennas : list of [x_m, y_m, z_m]

    Returns
    -------
    antennas_xyz : (M, 3) float64
    """
    return np.asarray(antennas, dtype=np.float64)


def compute_array_centroid(antennas_xyz: np.ndarray) -> np.ndarray:
    """Berechnet den Mittelpunkt (Centroid) des Antennenarrays.

    Returns
    -------
    centroid : (3,) float — [x, y, z] der Array-Mitte
    """
    return np.mean(antennas_xyz, axis=0)


def compute_distance_to_centroid(
    trajectory_positions: np.ndarray,
    centroid_xyz: np.ndarray,
) -> np.ndarray:
    """Distanz zwischen jedem Punkt der Drohnenbahn und dem Array-Centroid.

    Returns
    -------
    distance : (N,) float — Distanz pro Sample
    """
    return np.linalg.norm(trajectory_positions - centroid_xyz, axis=1)


def compute_distances_to_antennas(
    trajectory_positions: np.ndarray,
    antennas_xyz: np.ndarray,
) -> np.ndarray:
    """Distanzen zwischen Drohnenpfad und JEDEM Antennen-Element.

    Parameters
    ----------
    trajectory_positions : (N, 3) float
    antennas_xyz : (M, 3) float — i.d.R. (4, 3)

    Returns
    -------
    distances : (N, M) float — Distanzen zu jeder Antenne pro Sample
    """
    diff = trajectory_positions[:, np.newaxis, :] - antennas_xyz[np.newaxis, :, :]
    return np.linalg.norm(diff, axis=2)


def compute_direction_ground_truth(
    trajectory_positions: np.ndarray,
    array_centroid_xyz: np.ndarray,
) -> dict[str, np.ndarray]:
    """Berechnet Richtung der Drohne relativ zur Array-Mitte (Ground Truth).

    Dies ist NICHT ein DoA/Antenne-Schätzalgorithmus — es ist die wahre
    geometrische Richtung im Koordinatensystem des Arrays.

    Parameters
    ----------
    trajectory_positions : (N, 3) float [x_east, y_north, z_up]
    array_centroid_xyz : (3,) float Array-Mittelpunkt

    Returns
    -------
    result : dict mit:
        direction_vectors : (N, 3) Richtung vom Array zur Drohne
        true_range_m : (N,) Distanz in Meter
        true_azimuth_deg : (N,) Azimut im Bogenmaß → Grad
            - 0° = +X East
            - 90° = +Y North
            - -90°/180° = +/- X West
        true_elevation_deg : (N,) Elevationswinkel in Deg
    """
    # Richtungsvektor: Array-Mitte → Drohne
    direction_vectors = trajectory_positions - array_centroid_xyz  # (N, 3)

    # Reichweite
    true_range_m = np.linalg.norm(direction_vectors, axis=1)  # (N,)

    # Horizontale Distanz für Elevation
    horizontal_distance_m = np.linalg.norm(direction_vectors[:, :2], axis=1)

    # Azimut: arctan2(Y, X) → 0° = +X East
    azimuth_rad = np.arctan2(direction_vectors[:, 1], direction_vectors[:, 0])
    true_azimuth_deg = np.degrees(azimuth_rad)

    # Elevation: arctan2(Z, horizontaler Abstand)
    elevation_rad = np.arctan2(direction_vectors[:, 2], horizontal_distance_m)
    true_elevation_deg = np.degrees(elevation_rad)

    return {
        "direction_vectors": direction_vectors,
        "true_range_m": true_range_m,
        "true_azimuth_deg": true_azimuth_deg,
        "true_elevation_deg": true_elevation_deg,
    }
