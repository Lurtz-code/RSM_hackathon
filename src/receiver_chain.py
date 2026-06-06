"""Receiver chain module — einfache AWGN-Rausch- und ADC-Quantisierung.

Berechnet:
- Komplexes AWGN-Rauschen mit konfigurierbarem SNR
- Einfache ADC-Quantisierung (Real/Imag seperat)
"""

from __future__ import annotations

import numpy as np
from numpy.random import Generator, default_rng


def add_complex_awgn(
    signal: np.ndarray,
    snr_db: float,
    rng: Generator | None = None,
) -> np.ndarray:
    """Addiert komplexes weißes Gaußrauschen (AWGN) mit gewünschtem SNR.

    Parameters
    ----------
    signal : (M, N) complex128 — Input-Signal pro Antenne und Sample
    snr_db : float — Ziel-SNR in Dezibel
    rng : numpy.random.Generator optional — Reproducible-Rauschquelle

    Returns
    -------
    noisy_signal : (M, N) complex128 — Signal + Rauschen
    """
    if rng is None:
        rng = default_rng()

    # Mittlere Signalleistung über alle Antennen und Samples
    signal_power = np.mean(np.abs(signal) ** 2)

    # Rauschleistung basierend auf SNR
    noise_power = signal_power / (10.0 ** (snr_db / 10.0))

    # Standardabweichung für komplexe Normverteilung (Variance/N/2 pro Real/Imag)
    sigma = np.sqrt(noise_power / 2.0)

    # Komplexes Rauschen: Independent real + imag
    noise = sigma * (rng.standard_normal(size=signal.shape) + 
                      1j * rng.standard_normal(size=signal.shape))
    
    return signal + noise


def quantize_complex_adc(
    signal: np.ndarray,
    adc_bits: int,
    full_scale: float | None = None,
) -> np.ndarray:
    """Quantisiert Real- und Imaginärteil separat mit einfacher ADC-Kurve.

    Parameters
    ----------
    signal : (M, N) complex128 — Input-Signal pro Antenne und Sample
    adc_bits : int — ADC-Bit-Tiefe (2–24, aus Config validiert)
    full_scale : float optional — Maximalwert für Quantisierung. 
                  Falls None: wird aus Signal-Spitzenspannung bestimmt.

    Returns
    -------
    quantized_signal : (M, N) complex128 — Quantisiertes Signal
    """
    real_part = signal.real.copy()
    imag_part = signal.imag.copy()

    if full_scale is None:
        # Bestimme Full-Scale aus maximalen Absolutwerten von Real/Imag
        full_scale = max(np.max(np.abs(real_part)), np.max(np.abs(imag_part)))

    if full_scale == 0.0:
        # Kein Signal — nichts zu quantisieren
        return signal.copy()

    levels = 2 ** adc_bits
    step = 2.0 * full_scale / (levels - 1)

    def _quantize(x: np.ndarray) -> np.ndarray:
        # Clipping auf [−full_scale, +full_scale]
        x_clipped = np.clip(x, -full_scale, full_scale)
        # Quantisierung: Runden auf nächstes Level
        return np.round((x_clipped + full_scale) / step) * step - full_scale

    real_quantized = _quantize(real_part)
    imag_quantized = _quantize(imag_part)

    return real_quantized + 1j * imag_quantized


def apply_receiver_chain(
    received_clean: np.ndarray,
    snr_db: float,
    adc_bits: int,
    rng: Generator | None = None,
    enable_noise: bool = True,
    enable_adc: bool = True,
) -> dict[str, np.ndarray]:
    """Wendet die komplette Receiver-Chain an (Rauschen → ADC).

    Parameters
    ----------
    received_clean : (M, N) complex128 — Saubere 4-Kanal-Signale
    snr_db : float — SNR für AWGN
    adc_bits : int — ADC-Bit-Tiefe
    rng : numpy.random.Generator optional
    enable_noise : bool — Rauschen hinzufügen?
    enable_adc : bool — ADC-Quantisierung anwenden?

    Returns
    -------
    result : dict mit:
        received_noisy : (M, N) complex128 oder None
        received_adc   : (M, N) complex64 or None
        adc_full_scale : float — verwandter Full-Scale-Wert
                          (None wenn ADC deaktiviert)
    """
    if rng is None:
        rng = default_rng()

    result: dict[str, np.ndarray | float | None] = {
        "received_noisy": None,
        "received_adc": None,
        "adc_full_scale": None,
    }

    processed = received_clean.copy()

    if enable_noise:
        processed = add_complex_awgn(processed, snr_db, rng)
        result["received_noisy"] = processed

    if enable_adc:
        # Bestimme Full-Scale aus dem letzten verarbeiteten Signal
        full_scale = max(
            np.max(np.abs(result.get("received_noisy", processed).real)),
            np.max(np.abs(result.get("received_noisy", processed).imag)),
        )
        
        adq_signal = quantize_complex_adc(processed, adc_bits, full_scale)
        result["adc_full_scale"] = float(full_scale)

    if enable_noise and not enable_adc:
        result["received_adc"] = processed.astype(np.complex64)
    elif not enable_noise and enable_adc:
        result["received_adc"] = quantize_complex_adc(
            received_clean, adc_bits, full_scale
        )
    else:  # Both enabled — ADC bereits auf noisy angewendet
        pass

    return {k: v for k, v in result.items() if v is not None}
