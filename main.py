"""RSM Simulation — Hauptprogramm (Entry Point).

Aufruf:
    python main.py --config config               # Phase C (Standard)
    python main.py --config config --phase B     # Nur Phase B Geometry Demo
    python main.py --config config --phase C     # Explizit Phase C Hackathon Demo
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

# Projekt-Root ins sys.path einfügen, sodass src/ importierbar ist
_script_dir = Path(__file__).resolve().parent
if str(_script_dir) not in sys.path:
    sys.path.insert(0, str(_script_dir))


def main() -> None:
    """Parst CLI-Argumente und startet Phase B oder C."""
    parser = argparse.ArgumentParser(description="RSM Propagation Simulation")
    parser.add_argument(
        "--config",
        type=str,
        default="config",
        help="Pfad zum Config-Verzeichnis (Default: config)",
    )
    parser.add_argument(
        "--phase",
        type=str,
        default="C",
        choices=["B", "C"],
        help="Zu startende Phase (Standard: C)",
    )
    args = parser.parse_args()

    phase_letter = args.phase

    if phase_letter == "B":
        print("=== RSM Simulation — Phase B Geometry Demo ===\n")
        from src.core import run_phase_b
        
        run_phase_b(args.config)
        
        # Optionale Demoplots ausführen (wenn existierend)
        for plot_script_name in ["demo_plot.py"]:
            plot_script = _script_dir / plot_script_name
            if plot_script.exists():
                print(f"\n🖼️  Generiere {plot_script_name}...")
                result = subprocess.run(
                    [sys.executable, str(plot_script)],
                    cwd=str(_script_dir),
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                if result.returncode == 0:
                    print(result.stdout)

    elif phase_letter == "C":
        from src.core import run_phase_with_demo
        # Simulations-Pipeline ausführen
        run_phase_with_demo(args.config, phase_letter="C")
        
        # Wenn final_demo_plot.py existiert → zusätzlich Plots generieren
        script_dir = Path(__file__).resolve().parent
        plot_script = script_dir / "final_demo_plot.py"
        
        if plot_script.exists():
            print(f"\n📊 Generiere finale Hackathon-Diagramme...")
            result = subprocess.run(
                [sys.executable, str(plot_script)],
                cwd=str(script_dir),
                capture_output=True,
                text=True,
                timeout=120,
            )
                
            if result.returncode == 0:
                print(result.stdout)


if __name__ == "__main__":
    main()
