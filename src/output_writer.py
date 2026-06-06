"""Output Writer — speichert Waveform, Geometrie, Propagation und finale Outputs.

Enthält:
- write_phase_1_outputs (aus Phase 1)
- write_page_b_outputs (aus Phase B) 
- write_phase_c_outputs (neue Phase C finale Outputs)
"""

from __future__ import annotations

from pathlib import Path
import numpy as np


# =============================================================================
# Phase 1 Output Writer
# =============================================================================


def write_phase_1_outputs(
    waveform: np.ndarray,
    output_dir: Path,
    summary_text: str,
) -> None:
    """Schreibt transmitted_waveform.npy und phase_1_summary.txt ins Output-Verzeichnis.

    Parameter:
        waveform:     Komplexe Samples als NumPy-Array (N,) complex128
        output_dir:   Zielverzeichnis (wird ggf. erstellt)
        summary_text: Text der Zusammenfassung
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # Waveform speichern
    np.save(output_dir / "transmitted_waveform.npy", waveform)

    # Summary speichern
    summary_path = output_dir / "phase_1_summary.txt"
    summary_path.write_text(summary_text + "\n")


# =============================================================================
# Phase B Output Writer
# =============================================================================


def write_phase_b_outputs(
    waveform: np.ndarray,
    sample_times_s: np.ndarray,
    trajectory_positions: np.ndarray,
    antennas_xyz: np.ndarray,
    distance_to_centroid: np.ndarray,
    output_dir: Path,
    summary_text: str,
    distances_to_antennas: np.ndarray | None = None,
) -> None:
    """Speichert alle Phase-B-Outputs einschliesslich Geometrie-Daten.

    Parameter:
        waveform:             Transmitiertes Signal (N,) complex128
        sample_times_s:       Zeitvektor in Sekunden (N,)
        trajectory_positions: Drohnenpositionen (N, 3) float64
        antennas_xyz:         Antennenpositionen (4, 3) float64
        distance_to_centroid: Distanz zur Array-Mitte (N,) float64
        output_dir:           Zielverzeichnis
        summary_text:         Zusammenfassungstext
        distances_to_antennas: optional — Distanzen zu jeder Antenne (N, 4)
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Waveform
    np.save(output_dir / "transmitted_waveform.npy", waveform)

    # 2. Sample-Zeiten
    np.save(output_dir / "sample_times_s.npy", sample_times_s)

    # 3. Trajektorie
    np.save(output_dir / "trajectory_positions.npy", trajectory_positions)

    # 4. Antennen
    np.save(output_dir / "antennas_xyz.npy", antennas_xyz)

    # 5. Geometrie-Ground-Truth (NPZ mit mehreren Arrays)
    array_centroid = np.mean(antennas_xyz, axis=0)
    npz_data: dict[str, np.ndarray] = {
        "sample_times_s": sample_times_s,
        "trajectory_positions": trajectory_positions,
        "antennas_xyz": antennas_xyz,
        "distance_to_centroid": distance_to_centroid,
        "array_centroid_xyz": array_centroid,
    }
    if distances_to_antennas is not None:
        npz_data["distances_to_antennas"] = distances_to_antennas

    np.savez(output_dir / "geometry_ground_truth.npz", **npz_data)

    # 6. Summary (als .txt)
    summary_path = output_dir / "phase_b_summary.txt"
    summary_path.write_text(summary_text + "\n")


# =============================================================================
# Phase C Output Writer — Finale Hackathon-Demo
# =============================================================================


def write_phase_c_outputs(
    output_dir: str,
    transmitted_waveform: np.ndarray,
    sample_times_s: np.ndarray,
    trajectory_positions: np.ndarray,
    antennas_xyz: np.ndarray,
    array_centroid_xyz: np.ndarray,
    distances_to_antennas_m: np.ndarray,
    distance_to_centroid_m: np.ndarray,
    direction_vectors: np.ndarray,
    true_range_m: np.ndarray,
    true_azimuth_deg: np.ndarray,
    true_elevation_deg: np.ndarray,
    delays_s: np.ndarray,
    tdoa_s: np.ndarray,
    friis_amplitude: np.ndarray,
    carrier_phase: np.ndarray,
    received_clean: np.ndarray,
    received_noisy: np.ndarray | None = None,
    received_adc: np.ndarray | None = None,
    reference_antenna_index: int = 0,
    summary_text: str | None = None,
) -> None:
    """Schreibt alle Phase-C Output-Dateien.

    Parameters
    ----------
    output_dir : str — Ausgabeordner (Pfad oder Ordnername)
    transmitted_waveform : (N,) complex128 — Sende-Chirp
    sample_times_s : (N,) float64 — Sample-Zeitvektor
    trajectory_positions : (N, 3) float64 — Drohnenbahn pro Sample
    antennas_xyz : (M, 3) float64 — Antennen-Koordinaten i.d.R. (4, 3)
    array_centroid_xyz : (3,) float64 — Array-Mittelpunkt
    distances_to_antennas_m : (N, M) float64 — Distanzen zu jeder Antenne pro Sample
    distance_to_centroid_m : (N,) float64 — Distanz zur Array-Mitte
    direction_vectors : (N, 3) float64 — Richtung Vektor von Array zur Drohne
    true_range_m : (N,) float64 — Reichweite zu jedem Sample Zeitpunkts
    true_azimuth_deg : (N,) float64 — Azimutwinkel in Grad (0 = East → +90 North → 180 West)
    true_elevation_deg : (N,) float64 — Elevationswinkel in Deg (+X East, −X Y South, ±Z X/Z)
    delays_s : (N, M) float64 — Laufzeitverzögerung pro Antenne und Sample-Zeitpunkt
    tdoa_s : (N, M) float64 — Time-Difference-of-Arrival relativ zur Referenzantenne
    friis_amplitude : (N, M) float64 — Friis-Amplitude-Faktor
    carrier_phase : (N, M) complex128 — Phase Rotation per Antenne und Sample-Zeitstempel
    received_clean : (M, N) complex128 — Saubere 4-Kanal-Empfangssignale nach Propagation
    received_noisy : (M, N) complex128 or None — Mit AWGN-Rauschen überlagert?
    reference_antenna_index: int — ReferenceAntenne für TDOA-Berechnung. Standardreferenzantenne i.d.R. 0
    summary_text : str -- Zusammenfassungstext der Simulation (optional)
    """

    import os.path 

    # Erstelle den Ordner falls er noch nicht existiert  
    out_dir = Path(output_dir).resolve() if isinstance(output_dir, str) else output_dir    
    out_dir.mkdir(parents=True, exist_ok=True)


    # --- 1. transmitted_waveform.npy ---
    np.save(out_dir / "transmitted_waveform.npy", transmitted_waveform.astype(np.complex64))

    # --- 2. sample_times_s.npy ---
    np.save(out_dir / "sample_times_s.npy", sample_times_s)


    # --- 3. trajectory_positions.npy ---   
    np.save(out_dir / "trajectory_positions.npy", trajectory_positions)   

    # **5.** received_clean und optional weitere Signal-Signale:

  
    if received_noisy is not None:
        np.save(out_dir / "received_noisy.npy", received_noisy.astype(np.complex64))

    # --- 7. final_ground_truth.npz ---
    
    gt_dict = {
        "sample_times_s": sample_times_s,
        "trajectory_positions": trajectory_positions,
        "antennas_xyz": antennas_xyz,
        "array_centroid_xyz": array_centroid_xyz,
        "distance_to_centroid_m": distance_to_centroid_m,
        "distances_to_antennas_m": distances_to_antennas_m,
        "direction_vectors": direction_vectors,
        "true_range_m": true_range_m,
        "true_azimuth_deg": true_azimuth_deg,
        "true_elevation_deg": true_elevation_deg,
        "delays_s": delays_s,
        "tdoa_s": tdoa_s,
        "friis_amplitude": friis_amplitude,
        "carrier_phase": carrier_phase,
        "reference_antenna_index": np.array([reference_antenna_index]),
        "received_clean": received_clean,
    }

    if received_noisy is not None:
        gt_dict["received_noisy"] = received_noisy
    
    if received_adc is not None:
        gt_dict["received_adc"] = received_adc
   
  
    np.savez(out_dir / "final_ground_truth.npz", **gt_dict)


    # --- 8. phase_c_summary.txt ---
    if summary_text:
        with open(out_dir / "phase_c_summary.txt", "w") as f:
            f.write(summary_text + "\n")

    print(f"✅ Phase-C outputs written to {out_dir}")
