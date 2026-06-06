"""Phase B Demo Plot — pitch-taugliche Visualisierung.

Generiert eine PNG-Datei mit:
1. X/Y-Szene: Drohnenbahn + Antennen-Marker
2. Distanz zur Array-Mitte über Zeit

Aufruf:
    python demo_plot.py
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")  # Headless rendering — kein X11 nötig
import matplotlib.pyplot as plt


_SCRIPT_DIR = Path(__file__).resolve().parent
_OUTPUT_DIR = _SCRIPT_DIR / "outputs"


def generate_demo_plot() -> None:
    """Generiert den Demo-Plot."""
    
    # --- Daten laden ---
    trajectory = np.load(_OUTPUT_DIR / "trajectory_positions.npy")
    antennas = np.load(_OUTPUT_DIR / "antennas_xyz.npy")
    geo_data = dict(np.load(_OUTPUT_DIR / "geometry_ground_truth.npz"))
    sample_times_s = geo_data["sample_times_s"]
    distance_to_centroid = geo_data["distance_to_centroid"]
    
    # Zeit in ms für x-Achse
    t_ms = sample_times_s * 1e3
    
    # --- Plot erstellen ---
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    
    # === Linke Subplot: X/Y-Szene ===
    ax_left = axes[0]
    ax_left.set_title("RSM Phase B — Drohnenbahn + Antennen (X/Y)", 
                      fontsize=14, fontweight="bold")
    
    # Drohnenbahn zeichnen
    x_traj = trajectory[:, 0]
    y_traj = trajectory[:, 1]
    line, = ax_left.plot(x_traj, y_traj, "b-", linewidth=2, alpha=0.7, 
                         label="Drohnenbahn")
    
    # Start- und Endpunkt markieren
    ax_left.plot(x_traj[0], y_traj[0], "go", markersize=12, 
                 label="Start (T=0ms)", zorder=5)
    ax_left.plot(x_traj[-1], y_traj[-1], "ro", markersize=12, 
                 label="Ende (T=end)", zorder=5)
    
    # Antennen zeichnen
    ax_left.scatter(antennas[:, 0], antennas[:, 1], c="black", s=150, 
                    marker="x", linewidths=3, label="4-Antennen-Array", 
                    zorder=6)
    
    # Array-Mitte markieren
    centroid = np.mean(antennas, axis=0)
    ax_left.plot(centroid[0], centroid[1], "ks", markersize=8, alpha=0.5, 
                 label="Array-Mitte")
    
    ax_left.set_xlabel("X (Ost) / Meter", fontsize=12)
    ax_left.set_ylabel("Y (Nord) / Meter", fontsize=12)
    ax_left.grid(True, alpha=0.3)
    ax_left.legend(loc="best", fontsize=10)
    ax_left.axhline(y=0, color="gray", linestyle="--", linewidth=0.5, 
                   alpha=0.5)
    ax_left.axvline(x=0, color="gray", linestyle="--", linewidth=0.5, 
                   alpha=0.5)
    
    # === Rechte Subplot: Distanz über Zeit ===
    ax_right = axes[1]
    ax_right.set_title("Distanz zur Array-Mitte über Zeit", 
                       fontsize=14, fontweight="bold")
    
    line_r, = ax_right.plot(t_ms, distance_to_centroid, "m-", linewidth=2)
    ax_right.fill_between(t_ms, distance_to_centroid, alpha=0.3, color="purple")
    
    ax_right.set_xlabel("Zeit / Millisekunden", fontsize=12)
    ax_right.set_ylabel("Distanz zur Array-Mitte / Meter", fontsize=12)
    ax_right.grid(True, alpha=0.3)
    
    # Info-Box mit min/max Werten
    info_text = f"Min: {distance_to_centroid.min():.2f} m\nMax: {distance_to_centroid.max():.2f} m"
    ax_right.text(0.02, 0.95, info_text, transform=ax_right.transAxes, 
                  fontsize=11, verticalalignment="top",
                  bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))
    
    plt.tight_layout()
    
    # Speichern
    plot_path = _OUTPUT_DIR / "demo_geometry.png"
    fig.savefig(plot_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    
    print(f"✅ Demo-Plot gespeichert: {plot_path}")


if __name__ == "__main__":
    generate_demo_plot()
