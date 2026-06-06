"""Core — orchestrates Phase 1, Phase B, and Phase C pipelines."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Union

import numpy as np

from src.config_loader import AppConfig, load_config, resolve_output_dir
from src.generator import generate_lfm_chirp
from src.output_writer import write_phase_1_outputs, write_phase_b_outputs, write_phase_c_outputs
from src.trajectory_model import evaluate_trajectory, validate_post_spline
from src.geometry import (
    antennas_to_array,
    compute_array_centroid,
    compute_distance_to_centroid,
    compute_distances_to_antennas,
    compute_direction_ground_truth,
)


# =============================================================================
# Phase 1 helpers
# =============================================================================


def _build_phase_1_summary(app: AppConfig) -> str:
    """Erzeugt die Zusammenfassung für Phase 1."""
    sig = app.signal
    sim = app.simulation

    srate = sim.sample_rate_hz
    duration = sim.observation_duration_s
    samples = int(round(duration * srate))
    chirp_dur = sig.chirp_duration_s
    bw = sig.bandwidth_hz

    samples_per_chirp = int(round(chirp_dur * srate))
    num_chirps = duration / chirp_dur

    summary_lines = [
        "RSM Simulation — Phase 1 Chirp Generator",
        "Config directory: config",
        f"Sample rate: {srate:.1f} Hz",
        f"Bandwidth: {bw:.1f} Hz",
        f"Chirp duration: {chirp_dur!r} s",
        f"Observation duration: {duration!r} s",
        f"Samples: {samples}",
        f"Samples per chirp: {samples_per_chirp}",
        f"Number of chirps: {num_chirps:.1f}",
    ]

    return "\n".join(summary_lines)


def run_phase_1(config_dir: Union[str, Path]) -> None:
    """Führt den kompletten Phase-1-Pipeline aus."""
    app = load_config(config_dir)
    summary_text = _build_phase_1_summary(app)

    waveform = generate_lfm_chirp(
        sample_rate_hz=app.simulation.sample_rate_hz,
        bandwidth_hz=app.signal.bandwidth_hz,
        chirp_duration_s=app.signal.chirp_duration_s,
        observation_duration_s=app.simulation.observation_duration_s,
        rms_amplitude=1.0,
    )

    output_dir = resolve_output_dir(app)
    write_phase_1_outputs(waveform, output_dir, summary_text)

    rms_val = np.sqrt(np.mean(np.abs(waveform) ** 2))

    print(summary_text)
    print()
    print(f"Waveform RMS amplitude: {rms_val:.6f}")
    print("Output transmitted_waveform: outputs/transmitted_waveform.npy")
    print("Summary written to: phase_1_summary.txt")


# =============================================================================
# Phase B helpers and main entry point
# =============================================================================


def _build_phase_b_summary(app: AppConfig) -> str:
    """Erzeugt die Zusammenfassung für Phase B."""
    sig = app.signal
    sim = app.simulation

    srate = sim.sample_rate_hz
    obs_dur = sim.observation_duration_s
    num_samples = int(round(obs_dur * srate))

    bw = sig.bandwidth_hz
    chirp_dur = sig.chirp_duration_s

    # Trajektorie-Info
    num_waypoints = len(app.trajectory.waypoints)

    # Array-Info (wird hier noch berechnet, dann später eingesetzt)
    # Die konkreten Werte kommen vom caller zurück

    lines = [
        "RSM Simulation — Phase B Geometry",
        "Config directory: config",
        f"Sample rate: {srate:.1f} Hz",
        f"Observation duration: {obs_dur!r} s",
        f"Samples: {num_samples}",
        f"Waveform dtype: complex128",
        f"Trajectory waypoints: {num_waypoints}",
    ]

    return "\n".join(lines)


def _build_phase_b_full_summary(
    app: AppConfig,
    trajectory_positions: np.ndarray,
    distance_to_centroid: np.ndarray,
    centroid_xyz: np.ndarray,
    output_files: list[str],
    has_demo_plot: bool,
) -> str:
    """Erweitert die Phase-B-Zusammenfassung um Ergebniswerte."""
    lines = _build_phase_b_summary(app).split("\n")

    num_samples = len(trajectory_positions)
    bw = app.signal.bandwidth_hz
    chirp_dur = app.signal.chirp_duration_s

    lines.append(f"Bandwidth: {bw:.1f} Hz")
    lines.append(f"Chirp duration: {chirp_dur!r} s")
    lines.append(
        f"Observation duration: {app.simulation.observation_duration_s!r} s"
    )
    lines.append(f"Samples: {num_samples}")
    lines.append(f"Waveform dtype: complex128")
    lines.append(
        f"Trajectory waypoints: {len(app.trajectory.waypoints)}"
    )
    lines.append(
        f"Trajectory positions shape: {trajectory_positions.shape}"
    )
    lines.append(f"Antennas shape: (4, 3)")
    lines.append(
        f"Array centroid: [{centroid_xyz[0]:.2f}, {centroid_xyz[1]:.2f}, "
        f"{centroid_xyz[2]:.2f}]"
    )
    lines.append(
        f"Min distance to array centroid: {distance_to_centroid.min():.2f} m"
    )
    lines.append(
        f"Max distance to array centroid: {distance_to_centroid.max():.2f} m"
    )

    lines.append("")
    for f in output_files:
        lines.append(f"Output: {f}")
    if has_demo_plot:
        lines.append("Demo plot: outputs/demo_geometry.png")

    return "\n".join(lines)


def run_phase_b(config_dir: Union[str, Path]) -> None:
    """Führt den kompletten Phase-B-Pipeline aus.

    Sequenz:
      1. Config laden (signal + simulation + trajectory + array)
      2. Sample-Zeitvektor erzeugen
      3. LFM-Chirp generieren (Phase-1-Funktionalität bleibt erhalten)
      4. Trajektorie interpolieren (CubicSpline)
      5. Antennenarray verarbeiten und Distanzen berechnen
      6. Outputs schreiben
      7. Summary ausgeben

    Verwendet keine Propagation, keine Delays, keine Dämpfung.
    """
    # --- 1. Config laden ---
    app = load_config(config_dir)
    summary_base = _build_phase_b_summary(app)

    # --- 2. Sample-Zeitvektor ---
    sim = app.simulation
    srate = sim.sample_rate_hz
    obs_dur = sim.observation_duration_s
    num_samples = int(round(obs_dur * srate))
    sample_times_s = np.arange(num_samples, dtype=np.float64) / srate

    # --- 3. LFM-Chirp (Phase 1 bleibt erhalten) ---
    waveform = generate_lfm_chirp(
        sample_rate_hz=srate,
        bandwidth_hz=app.signal.bandwidth_hz,
        chirp_duration_s=app.signal.chirp_duration_s,
        observation_duration_s=obs_dur,
        rms_amplitude=1.0,
    )

    # --- 4. Trajektorie interpolieren ---
    traj_waypoints = app.trajectory.waypoints
    wp_times = np.array([wp[0] for wp in traj_waypoints])
    wp_positions = np.array([[p[1], p[2], p[3]] for p in traj_waypoints])

    trajectory_positions = evaluate_trajectory(
        wp_times, wp_positions, sample_times_s
    )

    # --- 5. Antennenarray + Distanzen ---
    antennas_xyz = antennas_to_array(app.array.antennas)
    centroid_xyz = compute_array_centroid(antennas_xyz)
    distance_to_centroid = compute_distance_to_centroid(
        trajectory_positions, centroid_xyz
    )

    optional_distances = compute_distances_to_antennas(
        trajectory_positions, antennas_xyz
    )

    # --- 6. Outputs schreiben ---
    output_dir = resolve_output_dir(app)
    write_phase_b_outputs(
        waveform=waveform,
        sample_times_s=sample_times_s,
        trajectory_positions=trajectory_positions,
        antennas_xyz=antennas_xyz,
        distance_to_centroid=distance_to_centroid,
        output_dir=output_dir,
        summary_text="",  # wird danach neu aufgebaut
        distances_to_antennas=optional_distances,
    )

    # --- 7. Vollständige Summary ---
    output_files = [
        "outputs/transmitted_waveform.npy",
        "outputs/sample_times_s.npy",
        "outputs/trajectory_positions.npy",
        "outputs/antennas_xyz.npy",
        "outputs/geometry_ground_truth.npz",
        "outputs/phase_b_summary.txt",
    ]

    full_summary = _build_phase_b_full_summary(
        app=app,
        trajectory_positions=trajectory_positions,
        distance_to_centroid=distance_to_centroid,
        centroid_xyz=centroid_xyz,
        output_files=output_files,
        has_demo_plot=False,  # wird nach Plot-Generierung aktualisiert
    )

    # Summary in Datei schreiben (überschreiben mit vollständigem Text)
    summary_path = output_dir / "phase_b_summary.txt"
    summary_path.write_text(full_summary + "\n")

    rms_val = np.sqrt(np.mean(np.abs(waveform) ** 2))

    print(full_summary)
    print()
    print(f"Waveform RMS amplitude: {rms_val:.6f}")


def run_phase_b_with_demo(config_dir: Union[str, Path], output_dir_path: Path = None) -> str | None:
    """Führt Phase B aus und generiert den Demo-Plot.

    Gibt den Pfad zur PNG-Datei zurück, oder None falls fehlerhaft.
    """
    run_phase_b(config_dir)

    # --- Trigger demo_plot.py ---
    script_dir = Path(__file__).resolve().parent.parent
    plot_script = script_dir / "demo_plot.py"

    if not plot_script.exists():
        print("⚠️  demo_plot.py nicht gefunden — Plot wird übersprungen")
        return None

    import subprocess
    result = subprocess.run(
        [sys.executable, str(plot_script)],
        cwd=str(script_dir),
        capture_output=True,
        text=True,
        timeout=120,
    )

    if result.returncode != 0:
        print(f"⚠️  demo_plot.py fehlgeschlagen:\n{result.stderr}")
        return None

    print(result.stdout)
    return str(script_dir / "outputs" / "demo_geometry.png")


# =============================================================================
# Phase C helpers and main entry point — Finale Hackathon-Demo
# =============================================================================


def _build_phase_c_summary(
    app: AppConfig,
    num_samples: int,
    trajectory_positions: np.ndarray,
    antennas_xyz: np.ndarray,
    centroid_xyz: np.ndarray,
    received_clean: np.ndarray,
    received_noisy: np.ndarray | None,
    received_adc_shape: tuple[int, ...] | None,
    distance_to_centroid_m: np.ndarray,
    true_azimuth_deg: np.ndarray,
    true_elevation_deg: np.ndarray,
    delays_s: np.ndarray,
    tdoa_s: np.ndarray,
    snr_db: float,
    adc_bits: int,
    output_files: list[str],
    has_demo_plot_paths: list[Path] | None = None,
) -> str:
    """Erzeugt die vollständige Phase-C-Zusammenfassung mit echten Werten."""

    n_samples = len(trajectory_positions)

    lines = [
        "RSM Simulation — Phase C Final Hackathon Demo",
        "Config directory: config",
        f"Sample rate: {app.simulation.sample_rate_hz:.1f} Hz",
        f"Observation duration: {app.simulation.observation_duration_s!r} s",
        f"Samples: {n_samples}",
        f"Carrier frequency: {app.signal.carrier_frequency_hz:.1f} Hz",
        f"Bandwidth: {app.signal.bandwidth_hz:.1f} Hz",
        "Waveform dtype: complex128",
        f"Trajectory waypoints: {len(app.trajectory.waypoints)}",
        f"Trajectory positions shape: {trajectory_positions.shape}",
        f"Antennas shape: (4, 3)",
        f"Array centroid: [{centroid_xyz[0]:.2f}, {centroid_xyz[1]:.2f}, "
        f"{centroid_xyz[2]:.2f}]",
        f"Received clean shape: {received_clean.shape}",
    ]

    if received_noisy is not None:
        lines.append(f"Received noisy shape: {received_noisy.shape}")

    if received_adc_shape is not None:
        lines.append(f"Received ADC shape: {received_adc_shape}")

    min_range = distance_to_centroid_m.min()
    max_range = distance_to_centroid_m.max()
    min_azimuth = true_azimuth_deg.min()
    max_azimuth = true_azimuth_deg.max()
    min_elevation = true_elevation_deg.min()
    max_elevation = true_elevation_deg.max()
    min_delay = delays_s.min() * 1e9  # Sekunden → Nanosekunden
    max_delay = delays_s.max() * 1e9
    max_tdoa_abs = np.max(np.abs(tdoa_s)) * 1e9  # ns

    lines.append(f"Min range to centroid: {min_range:.2f} m")
    lines.append(f"Max range to centroid: {max_range:.2f} m")
    lines.append(f"Azimuth range: {min_azimuth:.2f} deg to {max_azimuth:.2f} deg")
    lines.append(
        f"Elevation range: {min_elevation:.2f} deg to {max_elevation:.2f} deg"
    )
    lines.append(f"Min delay: {min_delay:.2f} ns")
    lines.append(f"Max delay: {max_delay:.2f} ns")
    lines.append(f"Max absolute TDOA: {max_tdoa_abs:.2f} ns")
    lines.append(f"SNR: {snr_db:.0f} dB")
    lines.append(f"ADC bits: {adc_bits}")

    # Alle Output-Dateien auflisten
    output_files_clean = [
        "outputs/transmitted_waveform.npy",
        "outputs/sample_times_s.npy",
        "outputs/trajectory_positions.npy",
        "outputs/antennas_xyz.npy",
        "outputs/received_clean.npy",
    ]

    if received_noisy is not None:
        output_files_clean.append("outputs/received_noisy.npy")

    if received_adc_shape is not None:
        output_files_clean.append("outputs/received_adc.npy")

    for f_path in output_files_clean:
        lines.append(f"Output: {f_path}")

    lines.append("Output: outputs/final_ground_truth.npz")
    lines.append(f"Summary: outputs/phase_c_summary.txt")

    if has_demo_plot_paths:
        for pp in has_demo_plot_paths:
            lines.append(f"Plot: outputs/{pp.name}")

    return "\n".join(lines)


def run_phase_c(
    config_dir: Union[str, Path],
    enable_noise: bool = True,
    enable_adc: bool = True,
) -> None:
    """Führt den kompletten Phase-C-Pipeline aus.

    Sequenz (wie im Lastenheft Kapitel 10.1 vorgegeben):
      1. Config laden
      2. Output-Ordner bestimmen und erstellen
      3. Sample-Zeitvektor erzeugen
      4. LFM-Chirp erzeugen
      5. Trajectory-Waypoints in NumPy-Arrays umwandeln
      6. Trajektorie auswerten
      7. Post-Spline-Höhenvalidierung ausführen
      8. Antennenarray laden
      9. Array-Mitte berechnen
      10. Distanz zur Array-Mitte berechnen
      11. Distanzen zu allen Antennen berechnen
      12. Direction Ground Truth berechnen
      13. Delays berechnen
      14. TDOA berechnen
      15. Friis-Amplitude berechnen
      16. Carrier-Phase berechnen
      17. Fractional-Delay-Propagation berechnen
      18. Receiver Chain anwenden (Rauschen + ADC)
      19. Summary-Text erzeugen
      20. Outputs schreiben
      21. Summary aufstdout ausgeben
    """
    from src.propagation import (
        propagate_to_antennas,
        compute_delays_s,
        compute_tdoa_s,
        physics_validation,
    )
    from src.receiver_chain import apply_receiver_chain

    # --- 1. Config laden ---
    app = load_config(config_dir)

    # --- 2. Output-Ordner ---
    output_dir = resolve_output_dir(app)
    output_dir.mkdir(parents=True, exist_ok=True)

    # --- 3. Sample-Zeitvektor ---
    sim = app.simulation
    srate = sim.sample_rate_hz
    obs_dur = sim.observation_duration_s
    num_samples = int(round(obs_dur * srate))
    sample_times_s = np.arange(num_samples, dtype=np.float64) / srate

    # --- 4. LFM-Chirp erzeugen ---
    waveform = generate_lfm_chirp(
        sample_rate_hz=srate,
        bandwidth_hz=app.signal.bandwidth_hz,
        chirp_duration_s=app.signal.chirp_duration_s,
        observation_duration_s=obs_dur,
        rms_amplitude=1.0,
    )

    # --- 5 + 6. Trajectory-Waypoints → Arrays → auswerten ---
    traj_waypoints = app.trajectory.waypoints
    wp_times = np.array([wp[0] for wp in traj_waypoints])
    wp_positions = np.array([[p[1], p[2], p[3]] for p in traj_waypoints])

    trajectory_positions = evaluate_trajectory(
        wp_times, wp_positions, sample_times_s
    )

    # --- 7. Post-Spline-Höhenvalidierung ---
    validate_post_spline(trajectory_positions)

    # --- 8 + 9. Antennenarray laden + Centroid berechnen ---
    antennas_xyz = antennas_to_array(app.array.antennas)
    centroid_xyz = compute_array_centroid(antennas_xyz)

    # --- 10. Distanz zur Array-Mitte berechnen ---
    distance_to_centroid_m = compute_distance_to_centroid(
        trajectory_positions, centroid_xyz
    )

    # --- 11. Distanzen zu allen Antennen berechnen ---
    distances_to_antennas_m = compute_distances_to_antennas(
        trajectory_positions, antennas_xyz
    )

    # --- 12. Direction Ground Truth berechnen ---
    direction_result = compute_direction_ground_truth(
        trajectory_positions, centroid_xyz
    )
    direction_vectors = direction_result["direction_vectors"]
    true_range_m = direction_result["true_range_m"]
    true_azimuth_deg = direction_result["true_azimuth_deg"]
    true_elevation_deg = direction_result["true_elevation_deg"]

    # --- 13. Delays berechnen ---
    delays_s = compute_delays_s(distances_to_antennas_m)

    # --- 14. TDOA berechnen ---
    reference_idx = app.receiver.reference_antenna_index
    tdoa_s = compute_tdoa_s(delays_s, reference_idx)

    # --- 15 + 16. Friis-Amplitude + Carrier-Phase ---
    carrier_freq = app.signal.carrier_frequency_hz
    propagation_result = propagate_to_antennas(
        transmitted_waveform=waveform,
        sample_times_s=sample_times_s,
        distances_to_antennas_m=distances_to_antennas_m,  # (N, 4)
        carrier_frequency_hz=carrier_freq,
    )
    received_clean = propagation_result["received_clean"]  # (4, N)
    friis_amplitude = propagation_result["friis_amplitude"]  # (N, 4)
    carrier_phase = propagation_result["carrier_phase"]  # (N, 4)

    # --- 17. Physics-Validierung ---
    physics_validation(
        distances_to_antennas_m=distances_to_antennas_m,
        delays_s=delays_s,
        tdoa_s=tdoa_s,
        received_clean=received_clean,
    )

    # --- 18. Receiver Chain anwenden (Noise + ADC) ---
    rng = np.random.default_rng(app.simulation.random_seed or 42)
    receiver_result = apply_receiver_chain(
        received_clean=received_clean,
        snr_db=app.receiver.snr_db,
        adc_bits=app.receiver.adc_bits,
        rng=rng,
        enable_noise=enable_noise,
        enable_adc=enable_adc,
    )

    received_noisy: np.ndarray | None = receiver_result.get("received_noisy", None)
    received_adc: np.ndarray | None = receiver_result.get("received_adc", None)

    # --- 19 + 20. Summary Text erzeugen und Outputs schreiben ---
    adc_shape = (4, num_samples) if received_adc is not None else None
    has_demo_plot_paths = []  # leer — Demoplots werden separat generiert

    summary_text = _build_phase_c_summary(
        app=app,
        num_samples=num_samples,
        trajectory_positions=trajectory_positions,
        antennas_xyz=antennas_xyz,
        centroid_xyz=centroid_xyz,
        received_clean=received_clean,
        received_noisy=received_noisy,
        received_adc_shape=adc_shape,
        distance_to_centroid_m=distance_to_centroid_m,
        true_azimuth_deg=true_azimuth_deg,
        true_elevation_deg=true_elevation_deg,
        delays_s=delays_s,
        tdoa_s=tdoa_s,
        snr_db=app.receiver.snr_db,
        adc_bits=app.receiver.adc_bits,
        output_files=[
            "outputs/transmitted_waveform.npy",
            "outputs/samples_times_s.npy",
            "outputs/trajectory_positions.npy",
            "outputs/antennas_xyz.npy",
            "outputs/received_clean.npy",
            "outputs/final_ground_truth.npz",
        ],
        has_demo_plot_paths=has_demo_plot_paths,
    )

    # --- 20. Alle Phase-C-Outputs schreiben ---
    write_phase_c_outputs(
        output_dir=output_dir,
        transmitted_waveform=waveform,
        sample_times_s=sample_times_s,
        trajectory_positions=trajectory_positions,
        antennas_xyz=antennas_xyz,
        array_centroid_xyz=centroid_xyz,
        distances_to_antennas_m=distances_to_antennas_m,
        distance_to_centroid_m=distance_to_centroid_m,
        direction_vectors=direction_vectors,
        true_range_m=true_range_m,
        true_azimuth_deg=true_azimuth_deg,
        true_elevation_deg=true_elevation_deg,
        delays_s=delays_s,
        tdoa_s=tdoa_s,
        friis_amplitude=friis_amplitude,
        carrier_phase=carrier_phase,
        received_clean=received_clean,
        received_noisy=received_noisy,
        received_adc=received_adc,
        reference_antenna_index=reference_idx,
        summary_text=summary_text,
    )

    # --- 21. Summary auf stdout ausgeben ---
    print(summary_text)


# =============================================================================
# main.py entry-point dispatcher — wird von main() verwendet
# =============================================================================


def run_phase_with_demo(
    config_dir: Union[str, Path],
    phase_letter: str = "C",
) -> None:
    """Run eine Phase + optional Demo-Plot."""

    if phase_letter == "B":
        run_phase_b(config_dir)
        # Demo-Plot ausführen wenn Datei vorhanden
        import subprocess
        
        script_dir = Path(__file__).resolve().parent.parent
        plot_script = script_dir / "demo_plot.py"
        
        if plot_script.exists():
            result = subprocess.run(
                [sys.executable, str(plot_script)],
                cwd=str(script_dir),
                capture_output=True,
                text=True,
                timeout=120,
            )

    elif phase_letter == "C":
        run_phase_c(config_dir)
        
        # Finale Demoplots ausführen wenn Dateien vorhanden
        import subprocess
        
        script_dir = Path(__file__).resolve().parent.parent
        for plot_script_name in ["demo_plot.py", "final_demo_plot.py"]:
            plot_script = script_dir / plot_script_name
            
            if plot_script.exists():
                print(f"\n🖼️  Generiere {plot_script_name}...")
                result = subprocess.run(
                    [sys.executable, str(plot_script)],
                    cwd=str(script_dir),
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                
                if result.returncode != 0:
                    print(f"⚠️  {plot_script_name} fehlgeschlagen: {result.stderr}")
                else:
                    print(result.stdout)
