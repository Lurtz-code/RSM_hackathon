# RSM Propagation Simulation — Projektstruktur

## Projektübersicht

Dieses Projekt simuliert die Ausbreitung eines Radar-Signals einer bewegten Drohne auf ein 4-Antennen-Array. Die Software ist modular strukturiert und erzeugt mathematisch realistische Rohdaten für nachgelagerte Algorithmen zur Positionsbestimmung (TDOA/DoA).

## Phase-Stände

### Phase 1 — Chirp Generator
Erzeugung eines deterministischen LFM-Chirps (Linear Frequency Modulated) als komplexe Baseband-Samples.
- Start: `python main.py --phase 1` oder `bash rsm_phase1.sh`
- Output: `outputs/transmitted_waveform.npy`

### Phase B — Geometry Demo
Erweiterung um konfigurierbare Drohnenbahn (CubicSpline) und 4-Antennenarray. Berechnet Geometrie-Daten ohne Ausbreitungsphysik.
- Start: `python main.py --config config` oder `bash rsm_phaseB.sh`
- Outputs: Alle `.npy`/`.npz`-Dateien + Demo-Plot

## Ordnerstruktur

```text
project-root/
├── config/
│   ├── signal.yaml              # Signalparameter (Freq, Bandbreite)
│   ├── simulation.yaml           # Simulationsparameter (Sample-Rate, Dauer)
│   ├── trajectory.yaml           # Drohnen-Bahn (Waypoints) — Phase B
│   └── array.yaml                # 4-Antennenarray-Koordinaten — Phase B
├── src/
│   ├── __init__.py              # Paket-Initialisierung
│   ├── config_loader.py          # Lädt YAMLs, validiert mit Pydantic
│   ├── generator.py             # LFM-Chirp Generator (Phase 1)
│   ├── trajectory_model.py       # CubicSpline-Trajektorien (Phase B)
│   ├── geometry.py               # Antennenarray-Berechnungen (Phase B)
│   ├── output_writer.py          # Schreibt .npy/.npz und Summary-Files
│   └── core.py                   # Orchestrierung der Simulations-Pipeline
├── outputs/
│   ├── transmitted_waveform.npy  # Komplexes Signal
│   ├── sample_times_s.npy        # Zeitskala in Sekunden
│   ├── trajectory_positions.npy  # Drohnenpositionen (N,3) — Phase B
│   ├── antennas_xyz.npy          # Antennen-Koordinaten (4,3) — Phase B
│   ├── geometry_ground_truth.npz # Geometrie-Basisdaten — Phase B
│   ├── phase_b_summary.txt       # Zusammenfassung der Simulation — Phase B
│   └── demo_geometry.png         # Visualisierung — Phase B
├── main.py                      # CLI-Einstieg (`python main.py --config config`)
├── demo_plot.py                 # Erzeugt Demo-Plot für Pitch/Demo-Zwecke
├── config_loader.py             # Config-Manager (lokal und in src/)
├── requirements.txt             # Python-Paketabhängigkeiten
├── rsm_phase1.sh               # Start-Skript für Phase 1
├── rsm_phaseB.sh               # Start-Skript für Phase B
├── README.md                    # Diese Datei — Installations- und Nutzungsanleitung
└── reports/                     # Projekt-Dokmentation (Lastenheft, Implementierungsprotokolle, etc.)
```

## Installation & Nutzung

### Voraussetzungen
- Python 3.11 oder höher
- pip-Paketmanager
- Git(optional)

### Schritt-für-Schritt Anleitungen für Linux/Unix:

#### 1. Abhängigkeiten installieren

```bash
cd /home/hermes/projects/aufklaerungsdrohnen-spotten-simulation
pip install -r requirements.txt
```

Oder im venv:
```bash
/home/hermes/.hermes/hermes-agent/venv/bin/python -m pip install -r requirements.txt
```

#### 2. Konfiguration anpassen (optional)

Editiere die YAML-Dateien in `config/`:
- `signal.yaml` — Signalfrequenz, Bandbreite und Dauer des Chirps
- `simulation.yaml` — Abtastrate, Gesamtdauer der Simulation
- `trajectory.yaml` — Wegpunkte der Drohne in 3D (x,y,z,t)
- `array.yaml` — Positionen der 4 Antennen im Raum (x,y,z)

#### 3. Phase 1 ausführen

```bash
cd ~/projects/aufklaerungsdrohnen-spotten-simulation/phase1_rsm
python main.py --config config
```

Oder verwende das Start-Skript:
```bash
bash rsm_phase1.sh
```

Dies erzeugt `transmitted_waveform.npy`.

#### 4. Phase B ausführen (Geometrie-Demo)

```bash
cd ~/projects/aufklaerungsdrohnen-spotten-simulation/phaseB_rsm
python main.py --config config
```

Oder mit dem Start-Skript:
```bash
bash rsm_phaseB.sh
```

Phase B führt automatisch:
1. Config-Laden und Validierung
2. LFM-Chirp-Generierung (Phase 1)
3. Trajektorien-Berechnung
4. Antennenarray-Geometrie
5. Distanzberechnungen zur Array-Mitte
6. Speichern von `.npy`, `.npz` und Summary-Dateien
7. Generiert den Demo-Plot `outputs/demo_geometry.png`

#### 5. Ergebnisse prüfen

```bash
ls -lah outputs/
# Oder für Details:
python3 -c "import numpy as np; data = np.load('outputs/transmitted_waveform.npy'); print(f'Shape: {data.shape}, dtype: {data.dtype}')"
```

## Technische Architektur

### Kernmodule

- **generator.py**: Erzeugt einen LFM-Chirp (`np.exp(j * phase(t))`) mit konfigurierbarer Bandbreite und Dauer.
- **core.py**: Orchestriert den gesamten Simulationsablauf — von Config-Laden über Signalgenerierung bis zur Ausgabe.
- **trajectory_model.py**: Interpoliert Drohnen-Wegpunkte mittels `scipy.interpolate.CubicSpline` für glatte, physikalisch plausible Bewegung.
- **geometry.py**: Berechnet Antennenpositionen, Array-Mittelpunkt und Distanzen im 3D-Raum.

### Konfigurationsmanagement

Alle YAML-Dateien werden mit Pydantic validiert. Das System verwarnt sofort bei ungültigen physikalischen Parametern (z.B. Sample-Rate < Nyquist-Frequenz).

## Projektentwicklung

Dieses Projekt nutzt Spec-Driven Development (SDD) — jede Phase wird dokumentiert und getestet, bevor die nächste beginnt (_Lastenheft → Konzept → Implementierung → Test → Freigabe_). _Phase C folgt nach Finalisierung von Phase B._
