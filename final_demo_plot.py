"""Final Demo Plot — pitch-taugliche Visualisierung für Phase C Hackathon-Demo.

Generiert 4 PNG-Dateien aus final_ground_truth.npz:
1. final_demo_overview.png — X/Y-Szene mit Drohnenbahn und Direction Ground Truth
2. direction_ground_truth.png — Azimut, Elevation, Range über Zeit
3. tdoa_delays.png — Delays pro Antenne und TDOA relativ zu Referenzantenne
4. received_signals_preview.png — Realteil der ersten 1000 Samples aller 4 Kanäle
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")  # Headless rendering, kein X11 nötig
import matplotlib.pyplot as plt

_SCRIPT_DIR = Path(__file__).resolve().parent
_OUTPUT_DIR = _SCRIPT_DIR / "outputs"


def load_all_outputs() -> dict:
    """Lädt final_ground_truth.npz und gibt alle Arrays als dict zurück."""
    gt_path = _OUTPUT_DIR / "final_ground_truth.npz"
    if not gt_path.exists():
        raise FileNotFoundError(f"Output nicht gefunden: {gt_path}")

    with np.load(gt_path) as gt_data:
        return {key: gt_data[key] for key in gt_data.files}


def generate_overview_plot(data: dict) -> None:
    """X/Y-Szene mit Drohnenbahn, Antennen und Direction Vector."""
    trajectory = data["trajectory_positions"]
    antennas = data["antennas_xyz"]
    cx, cy = float(antennas[:, 0].mean()), float(antennas[:, 1].mean())

    fig, ax = plt.subplots(figsize=(14, 8))
    x_traj, y_traj = trajectory[:, 0], trajectory[:, 1]

    # Grid und Achsen
    ax.set_title("RSM Phase C — Hackathon Demo: Übersicht 2D", fontsize=16, fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.axhline(0, color="gray", linestyle="--", linewidth=0.8, alpha=0.5)
    ax.axvline(0, color="gray", linestyle="--", linewidth=0.8, alpha=0.5)

    # Drohnenbahn
    ax.plot(x_traj, y_traj, "b-", linewidth=2.5, alpha=0.7, label="Drohnenbahn")
    ax.plot(x_traj[0], y_traj[0], "go", markersize=14, label="Start (t=0 ms)", zorder=6)
    ax.plot(x_traj[-1], y_traj[-1], "ro", markersize=14, label="Ende", zorder=6)

    # Array-Centroid
    ax.plot(cx, cy, "ws", markersize=12, markeredgewidth=2.5, label="Array-Centroid", zorder=7)

    # Antennen
    ax.scatter(antennas[:, 0], antennas[:, 1], c="black", s=180, marker="x", linewidths=3.5,
               label="4-Antennen-Array", zorder=6)

    # Pfeil vom Array zum mittleren Punkt der Drohne
    mid_idx = len(trajectory) // 2
    ax.annotate("", xy=(x_traj[mid_idx], y_traj[mid_idx]), xytext=(cx, cy),
                arrowprops=dict(arrowstyle="->", color="red", lw=3))

    x_margin = max(abs(x_traj.max() - x_traj.min()), 20) * 1.1
    y_margin = max(abs(y_traj.max() - y_traj.min()), 20) * 1.1
    ax.set_xlim(min(x_traj) - x_margin, max(x_traj) + x_margin)
    ax.set_ylim(min(y_traj) - y_margin, max(y_traj) + y_margin)

    ax.set_xlabel("X (Ost) / Meter", fontsize=14)
    ax.set_ylabel("Y (Nord) / Meter", fontsize=14)
    ax.legend(loc="best", fontsize=12, framealpha=0.9)
    fig.tight_layout()


def generate_direction_plot(data: dict) -> None:
    """3 Subplots: Azimut, Elevation, Range über Zeit."""
    t_ms = data["sample_times_s"] * 1e3
    azimuth_deg = data["true_azimuth_deg"]
    elevation_deg = data["true_elevation_deg"]
    true_range_m = data["true_range_m"]

    fig, axes = plt.subplots(3, 1, figsize=(14, 9), sharex=True)

    axes[0].plot(t_ms, azimuth_deg, "b-", linewidth=2)
    axes[0].set_ylabel("Azimut / °\n(0°=East, 90°=North)", fontsize=12)
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(t_ms, elevation_deg, "g-", linewidth=2)
    axes[1].set_ylabel("Elevation / °\n(+Z=Up)", fontsize=12)
    axes[1].grid(True, alpha=0.3)

    axes[2].plot(t_ms, true_range_m, "r-", linewidth=2.2)
    axes[2].set_ylabel("Range / m", fontsize=12)
    axes[2].set_xlabel("Zeit / ms", fontsize=14)
    axes[2].grid(True, alpha=0.3)

    fig.suptitle("RSM Phase C — Direction Ground Truth", fontsize=16, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])


def generate_tdoa_delays_plot(data: dict) -> None:
    """2 Subplots: Absolute Delays (ns) pro Antenne + TDOA relativ Referenzantenne."""
    t_ms = data["sample_times_s"] * 1e3
    delays_ns = data["delays_s"] * 1e9  # Sekunden → Nanosekunden
    tdoa_ns = data["tdoa_s"] * 1e9     # Sekunden → Nanosekunden
    ref_idx = int(data["reference_antenna_index"][0])

    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

    for i in range(delays_ns.shape[1]):
        alpha = 1.0 if i == ref_idx else 0.6
        axes[0].plot(t_ms, delays_ns[:, i], label=f"Ant {i}" + (" (Ref)" if i == ref_idx else ""),
                     linewidth=2, alpha=alpha)

    axes[0].set_ylabel("Delay / ns", fontsize=12)
    axes[0].set_title(f'RSM Phase C — Time of Arrival (TOA)\nReferenzantenne: Ant {ref_idx}',
                      fontsize=14, fontweight="bold")
    axes[0].legend(loc="best", fontsize=11, framealpha=0.9, ncol=2)
    axes[0].grid(True, alpha=0.3)

    # TDOA: Referenzantenne auf 0 halten für bessere Lesbarkeit
    for i in range(delays_ns.shape[1]):
        if i == ref_idx:
            continue
        axes[1].plot(t_ms, tdoa_ns[:, i], label=f"Ant {i}", linewidth=2)

    axes[1].axhline(0, color="gray", linestyle="--", linewidth=1, alpha=0.5)
    axes[1].set_ylabel("TDOA / ns", fontsize=12)
    axes[1].set_xlabel("Zeit / ms", fontsize=14)
    axes[1].legend(loc="best", fontsize=11, framealpha=0.9, ncol=2)
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()


def generate_received_signals_plot(data: dict) -> None:
    """2 Subplots: Realteil + Betrag der ersten 1000 Samples aller 4 Kanäle."""
    n_samples = min(1000, data["received_clean"].shape[1])

    received_clean = data["received_clean"]
    t_sub = np.arange(n_samples)

    fig, axes = plt.subplots(2, 1, figsize=(14, 8))

    # Realteil
    colors = ["#e41a1c", "#377eb8", "#4daf4a", "#984ea3"]
    for i in range(4):
        real_part = received_clean[i, :n_samples].real
        axes[0].plot(t_sub, real_part, color=colors[i], label=f"Ant {i}", linewidth=1.5)

    axes[0].set_ylabel("Realteil", fontsize=12)
    axes[0].set_title('RSM Phase C — Empfangssignal-Preview (Realteil)', fontsize=14, fontweight="bold")
    axes[0].legend(loc="best", fontsize=11, framealpha=0.9)
    axes[0].grid(True, alpha=0.3)

    # Betrag
    for i in range(4):
        mag = np.abs(received_clean[i, :n_samples])
        axes[1].plot(t_sub, mag, color=colors[i], label=f"Ant {i}", linewidth=1.5)

    axes[1].set_ylabel("Betrag |r|", fontsize=12)
    axes[1].set_xlabel("Sample-Index [0–{0}]".format(n_samples - 1), fontsize=14)
    axes[1].legend(loc="best", fontsize=11, framealpha=0.9)
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()


def main() -> None:
    """Generiert alle 4 Plots und speichert sie im outputs_Ordner."""
    print("📊 Lade finale Ground Truth Daten für Plot...")

    gt_data = load_all_outputs()
    for k in ["received_clean", "received_noisy", "received_adc"]:
        if k in gt_data:
            print(f"✅ {k} shape: {gt_data[k].shape}")

    try:
        generate_overview_plot(gt_data)
        plt.savefig(_OUTPUT_DIR / "final_demo_overview.png", dpi=150, bbox_inches="tight")
        plt.close()
        print("🖼️  final_demo_overview.png ✓")

        generate_direction_plot(gt_data)
        plt.savefig(_OUTPUT_DIR / "direction_ground_truth.png", dpi=150, bbox_inches="tight")
        plt.close()
        print("🖼️  direction_ground_truth.png ✓")

        generate_tdoa_delays_plot(gt_data)
        plt.savefig(_OUTPUT_DIR / "tdoa_delays.png", dpi=150, bbox_inches="tight")
        plt.close()
        print("🖼️  tdoa_delays.png ✓")

        generate_received_signals_plot(gt_data)
        plt.savefig(_OUTPUT_DIR / "received_signals_preview.png", dpi=150, bbox_inches="tight")
        plt.close()
        print("🖼️  received_signals_preview.png ✓")

    except Exception as e:
        print(f"\n⚠️  Plot-Generierung fehlgeschlagen:\n{e}")


if __name__ == "__main__":
    main()
