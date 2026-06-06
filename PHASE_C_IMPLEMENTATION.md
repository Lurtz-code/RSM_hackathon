# RSM — FINALE IMPLEMENTIERUNG PHASE C

**Ziel:** Hackathon-Demo mit vollständigem Propagation Pipeline einschließlich Direction Ground Truth, Delays/TDOA, Friis-Dämpfung, Carrier-Phase, Fractional Delay und ADC-Simulation.

## 🏗️ Architektur (11 Dateien)

### Kernmodule
| Modul | Beschreibung | Status |
|-------|-------------|--------|
| `config_loader.py` | Pydantic Config: SignalConfig + SimulationConfig + TrajectoryConfig + ArrayConfig + **ReceiverConfig** (NEU) | ✅ |
| `generator.py` | LFM-Chirp Generator — unverändert aus Phase B | ✅ |
| `trajectory_model.py` | CubicSpline-Interpolation + Höhen-Validierung nach Spline | ✅ |
| `geometry.py` | Array-Centroid, Distanzen, **Direction Ground Truth** (NEU) | ✅ |
| `propagation.py` | Friis-Amplitude, Carrier-Phase, Fractional Delay, TDOA (völlig neu) | ✅ |
| `receiver_chain.py` | AWGN-Rauschen + Complex ADC Quantisierung (vollständig neu) | ✅ |
| `output_writer.py` | phase_1_outputs + phase_b_outputs + **finale Ground Truth NPZ+Summary** | ✅ |
| `core.py` | run_phase_c() — Orchestrierung nach Lastenheft Kapitel 10.1 | ✅ |
| `main.py` | CLI Dispatcher: --phase B oder C | ✅ |
| `final_demo_plot.py` | 4 pitch-taugliche Plots ( overview, direction, TDOA, signals ) | ✅ |

### Konfiguration
| Config-Datei | Inhalt | Status |
|-------------|--------|--------|
| `config/signal.yaml` | carrier_frequency: 5.8 GHz, bandwidth: 10 MHz, chirp_duration: 100 µs | ✅ |
| `config/simulation.yaml` | duration: 5 ms, sample_rate: 20 MSPS | ✅ |
| `config/trajectory.yaml` | 3 Waypoints (Start bei z=200m, Ziel bei ~70m) | ✅ |
| `config/array.yaml` | 4 Antennen-Positionen (kleines nicht-planares Array) | ✅ |
| `config/receiver.yaml` | SNR: 25 dB, ADC: 12 Bit, Noise+ADC an, Ref-Antenne: 0 | ✅ |

## 🔬 Mathematische Grundlagen

### Propagation (propagation.py)
```python
# Delay pro Antenne: t_i = d_i / c (c = Speed of Light)
delays_s = distances_to_antennas_m / SPEED_OF_LIGHT_M_S

# Friis-Amplitude: A = λ/(4πr), nicht 1/r²
wavelength = SPEED_OF_LIGHT_M_S / carrier_frequency_hz
friis_amplitude = wavelength / (4 * π * distances)

# Carrier-Phase-Rotation: exp(-j·2π·f_c·t)
carrier_phase = exp(-1j · 2π · fc · delays_s)

# Fraktionaler Delay per linearer Interpolation
shifted_signal = interp(transmitted_waveform, sample_times, retarded_times)

# Empfangssignal pro Antenne: r_i(t) = s(t-τ_i) · A_i · e^{-j·2π·fc·τ_i}
received[i] = shifted_signal * friis_amplitude[:, i] * carrier_phase[:, i]
```

### TDOA (Time Difference of Arrival)
```python
# Relativ zur Referenzantenne (i.d.R. Index 0)
tdoa_s[:, ref_idx] == 0 für alle Samples
max_abs_tdoa = ~0.42 ns im Demo-Szenario
```

### AWGN + ADC (receiver_chain.py)
```python
# Komplexes weißes Gaußrauschen mit Ziels-RSNR
signal_power = mean(|s|²)
noise_power = signal_power / 10^(SNR_db/10)
sigma = sqrt(noise_power / 2)  # Pro Real- und Imagärteil
  
# Einfache ADC-Quantisierung (Real/Imag getrennt)
levels = 2^ADC_Bits
quantized = quantize(real + j·imag, levels=4096 for 12-bit)
```

## 📈 Ergebnisse Phase C Demo

**Kernzahlen:**
- `Samples`: 100.000 in 5 ms bei 20 MSPS
- `Carrier Frequency`: 5.8 GHz (L-Band)
- `Bandwidth`: 10 MHz Chirp
- **Range**: 170–197 m zur Array-Mitte
- **Azimuth Range**: 56.3° bis 123.7° (Ost → Nord-Ost)
- **Elevation Range**: 23.9° bis 28.1°
- **Max Delay**: 658.1 ns
- **Max TDOA**: 0.42 ns
- `SNR`: 25 dB mit AWGN
- `ADC Bits`: 12 Bit

## 📊 finale_ground_truth.npz Inhalt

| Array | Shape | Beschreibung |
|-------|-------|-------------|
| `received_clean` | (4, 100000) complex64 | Fraktional-Delay Propagation zu 4 Antennen |
| `received_noisy` | (4, 100000) complex64 | Nach AWGN-Rauschen (+25 dB SNR) |
| `delay` | (100000, 4) float64 | Laufzeiten pro Sample und Antenne |
| `tdoa_s` | (100000, 4) float64 | TDOA relativ zur Referenzantenne |
| `direction_vectors` | (100000, 3) float64 | Richtung vom Array zur Drohne pro Sample |
| `true_range_m` | (100000,) float64 | Distanz in Meter zum Array-Centroid |
| `true_azimuth_deg` | (100000,) float64 | Azimutwinkel 0°=East → 90°=North |
| `true_elevation_deg` | (100000,) float64 | Elevationswinkel +Z=X/Z |
| `sample_times_s` | (100000,), float64 Zeitvektor |
| `trajectory_positions` | (100000, 3) float64 — Drohnenbahn über Zeit |
| `antennas_xyz` | (4, 3) float64 — Antennen-Positionen |

## 🎨 Demoplots (final_demo_plot.py)

4 hochauflösende Pitch-taugliche PNGs:
1. **final_demo_overview.png** — X/Y-Szene mit Drohnenbahn, Start/Endpunkt, Array-Centroid und Direction Vector Arrow
2. **direction_ground_truth.png** — 3 Subplots übereinander: Azimut, Elevation, Range über Zeit (ms)
3. **tdoa_delays.png** — Relative Delays pro Antenne (ns) + TDOA relativ Hauptantenne
4. **received_signals_preview.png** — Realteil und Betrag |r| der ersten 1000 Samples für alle 4 Kanäle

## ✅ Validation & Testing

```bash
# Vollständige Pipeline
cd ~/projects/aufklaerungsdrohnen-spotten-simulation/phaseC_rsm
rm -rf outputs/
python main.py --config config --phase C

# Oder mit Bash-Wrapper
chmod +x rsm_phaseC.sh
bash rsm_phaseC.sh
```

**Validierung:** ✅ Alle 11 Module, ✅ Outputs, ✅ Plots, ✅ No Errors

## 🔮 Nächste Schritte (Phase D)

Für fortgeschrittenes DoA und Tracking:
- TDOA-Schätzung über Cross-Correlation / GCC-PHAT
- MUSIC/ESPRIT DoA Algorithmus
- Kalman-Filter für Drohnenpositionsschätzung
- Rauschreduktion (Mittelwertbildung über Chirps)
