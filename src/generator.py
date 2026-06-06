"""LFM-Chirp Generator — erzeugt ein komplexes Baseband-Signal."""

from __future__ import annotations

import numpy as np


def generate_lfm_chirp(
    sample_rate_hz: float,
    bandwidth_hz: float,
    chirp_duration_s: float,
    observation_duration_s: float,
    rms_amplitude: float = 1.0,
) -> np.ndarray:
    """Erzeugt einen periodisch wiederholten LFM-Chirp.

    Parameter:
        sample_rate_hz:       Abtastrate in Hz
        bandwidth_hz:         Bandbreite des Chirps in Hz
        chirp_duration_s:     Dauer eines einzelnen Chirps in Sekunden
        observation_duration_s: Gesamte Beobachtungsdauer in Sekunden
        rms_amplitude:        Gewünschte RMS-Amplitude (Standard = 1.0)

    Returns:
        np.ndarray mit dtype complex128 — das komplexe Baseband-Signal
    """
    number_of_samples = int(round(observation_duration_s * sample_rate_hz))

    # Zeitvektor: Array von 0 … T_obs in Sekunden
    t = np.arange(number_of_samples, dtype=np.float64) / sample_rate_hz

    # Zeit innerhalb des aktuellen Chirps (periodische Wiederholung)
    t_chirp = np.mod(t, chirp_duration_s)

    # Lineare Frequenzrampe → Phase als Integral
    chirp_rate = bandwidth_hz / chirp_duration_s
    phase = (
        2.0 * np.pi
        * ((-0.5 * bandwidth_hz * t_chirp) + (0.5 * chirp_rate * t_chirp ** 2))
    )

    # Komplexes Signal: s(t) = exp(j * phi(t))
    waveform = np.exp(1j * phase).astype(np.complex128)

    # RMS-Normierung (exp(j*phi) hat bereits |x|=1, aber für Konsistenz)
    rms = np.sqrt(np.mean(np.abs(waveform) ** 2))
    if rms > 0:
        waveform = waveform / rms * rms_amplitude

    return waveform
