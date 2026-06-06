"""Propagation module — physikalisch plausible Signalübertragung zur Drohne.

Berechnet:
- Laufzeitverzögerungen (delays)
- TDOA Ground Truth
- Friis-Amplitudendämpfung
- Carrier-Phasenrotation
- Fractional Delay per linearer Interpolation
- 4-Kanal-Empfangssignal (received_clean)
"""

from __future__ import annotations

import numpy as np


SPEED_OF_LIGHT_M_S = 299_792_458.0


def compute_delays_s(distances_to_antennas_m: np.ndarray) -> np.ndarray:
    """Berechnet Laufzeitverzögerung pro Antenne (t = d / c).

    Parameters
    ----------
    distances_to_antennas_m : (N, M) float — Distanzen zu M Antennen pro Sample N

    Returns
    -------
    delays_s : (N, M) float — Verzögerung pro Antenne in Sekunden
    """
    return distances_to_antennas_m / SPEED_OF_LIGHT_M_S


def compute_tdoa_s(
    delays_s: np.ndarray, reference_antenna_index: int = 0
) -> np.ndarray:
    """Berechnet TDOA (Time Difference of Arrival) relativ zur Referenzantenne.

    Parameters
    ----------
    delays_s : (N, M) float — Delays pro Sample und Antenne
    reference_antenna_index : int — Index der Referenzantenne (Standard: 0)

    Returns
    -------
    tdoa_s : (N, M) float — TDOA relativ zur Referenzantenne
        tdoa_s[:, reference_antenna_index] == 0
    """
    reference = delays_s[:, reference_antenna_index : reference_antenna_index + 1]  # (N, 1)
    return delays_s - reference


def compute_friis_amplitude(
    distances_to_antennas_m: np.ndarray, carrier_frequency_hz: float
) -> np.ndarray:
    """Berechnet Friis-Signal-Amplitudenfaktor pro Antenne.

    Für komplexe Ampitude gilt: A = λ / (4πr), nicht 1/r².

    Parameters
    ----------
    distances_to_antennas_m : (N, M) float
    carrier_frequency_hz : float — Trägerfrequenz Hz

    Returns
    -------
    friis_amplitude : (N, M) float — Amplituden-Faktor > 0
    """
    wavelength_m = SPEED_OF_LIGHT_M_S / carrier_frequency_hz
    return wavelength_m / (4.0 * np.pi * distances_to_antennas_m)


def compute_carrier_phase_rotation(
    delays_s: np.ndarray, carrier_frequency_hz: float
) -> np.ndarray:
    """Berechnet Carrier-Phasenrotation exp(-j · 2π · f_c · t).

    Parameters
    ----------
    delays_s : (N, M) float
    carrier_frequency_hz : float

    Returns
    -------
    carrier_phase : (N, M) complex128 — Phase-Rotation pro Antenne und Sample
    """
    return np.exp(-1j * 2.0 * np.pi * carrier_frequency_hz * delays_s)


def fractional_delay_linear(
    waveform: np.ndarray,
    sample_times_s: np.ndarray,
    query_times_s: np.ndarray,
) -> np.ndarray:
    """Komplexe lineare Interpolation eines Chirp-Signals bei beliebigen Zeiten.

    Zeitwerte außerhalb von [sample_times_s[0], sample_times_s[-1]]
    ergeben 0 + 0j.

    Parameters
    ----------
    waveform : (N,) complex128 — Baseband-Chirp
    sample_times_s : (N,) float — Zeiten zu den Samples
    query_times_s : (M,) float — Interpolierte Zeitpunkte für eine Antenne

    Returns
    -------
    result : (M,) complex128 — Interpoliertes Signal
    """
    real_interp = np.interp(
        query_times_s, sample_times_s, waveform.real, left=0.0, right=0.0
    )
    imag_interp = np.interp(
        query_times_s, sample_times_s, waveform.imag, left=0.0, right=0.0
    )
    return real_interp + 1j * imag_interp


def propagate_to_antennas(
    transmitted_waveform: np.ndarray,
    sample_times_s: np.ndarray,
    distances_to_antennas_m: np.ndarray,
    carrier_frequency_hz: float,
) -> dict[str, np.ndarray]:
    """Berechnet das physikalisch plausible 4-Kanal-Empfangssignal.

    Pipeline pro Antenne i:
    1. retarded_times = sample_times - delays[:, i]
    2. shifted_signal = interp(transmitted_waveform, sample_times, retarded_times)
    3. received[i, :] = shifted_signal × friis_amplitude[:, i] × carrier_phase[:, i]

    Parameters
    ----------
    transmitted_waveform : (N,) complex128 — Sende-Chirp
    sample_times_s : (N,) float — Sample-Zeiten
    distances_to_antennas_m : (N, M) float — Distanzen zu M Antennen pro Sample
    carrier_frequency_hz : float — Trägerfrequenz

    Returns
    -------
    result : dict mit:
        received_clean : (M, N) complex128 — Saubere 4-Kanal-Empfangssignale
        friis_amplitude : (N, M) float — Friis-Faktoren
        carrier_phase : (N, M) complex128 — Phase-Rotationen
    """
    n_samples = len(sample_times_s)
    n_antennas = distances_to_antennas_m.shape[1]

    # Delays berechnen
    delays_s = compute_delays_s(distances_to_antennas_m)
    
    # Friis-Amplitude und Carrier-Phase
    friis_amplitude = compute_friis_amplitude(distances_to_antennas_m, carrier_frequency_hz)
    carrier_phase = compute_carrier_phase_rotation(delays_s, carrier_frequency_hz)

    received_clean = np.zeros((n_antennas, n_samples), dtype=np.complex128)

    for i in range(n_antennas):
        # Retardierte Zeiten für Antenne i
        retarded_times_s = sample_times_s - delays_s[:, i]  # (N,)

        # Fractional Delay per linearer Interpolation
        shifted_signal = fractional_delay_linear(
            transmitted_waveform, sample_times_s, retarded_times_s
        )  # (N,) complex128

        # Multipliziere mit Dämpfung und Phase
        received_clean[i, :] = shifted_signal * friis_amplitude[:, i] * carrier_phase[:, i]

    return {
        "received_clean": received_clean,  # (M, N)
        "friis_amplitude": friis_amplitude,  # (N, M)
        "carrier_phase": carrier_phase,  # (N, M)
    }


def physics_validation(
    distances_to_antennas_m: np.ndarray,
    delays_s: np.ndarray,
    tdoa_s: np.ndarray,
    received_clean: np.ndarray,
) -> None:
    """Validiert physikalische Plausibilität der berechneten Daten.

    Raises ValueError wenn nicht gültig.
    """
    # Shapes prüfen
    n_samples, n_antennas = distances_to_antennas_m.shape
    
    if delays_s.shape != (n_samples, n_antennas):
        raise ValueError(
            f"Invalid propagation: delays_s shape {delays_s.shape} "
            f"doesn't match expected ({n_samples}, {n_antennas})"
        )
    
    if tdoa_s.shape != (n_samples, n_antennas):
        raise ValueError(
            f"Invalid propagation: tdoa_s shape {tdoa_s.shape} "
            f"doesn't match expected ({n_samples}, {n_antennas})"
        )
    
    if received_clean.shape[1] != n_samples:
        raise ValueError(
            f"Invalid propagation: received_clean row count {received_clean.shape[1]} "
            f"doesn't match sample count {n_samples}"
        )

    # All positive distances
    if not np.all(distances_to_antennas_m > 0):
        raise ValueError("Invalid propagation: all distances must be > 0")
    
    # All positive delays
    if not np.all(delays_s > 0):
        raise ValueError("Invalid propagation: all delays must be > 0")

    # No NaN or Inf in output signals
    if not np.all(np.isfinite(received_clean)):
        nan_indices = np.where(~np.isfinite(received_clean))
        raise ValueError(
            f"Invalid propagation: received_clean contains NaN/Inf at indices {list(zip(*nan_indices[:5]))}"
        )
