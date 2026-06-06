#!/usr/bin/env bash
# ==========================================================
# RSM Phase 1 Chirp Generator — START SKRIPT
# ==========================================================
# Dieses Skript ist NÖTIG, weil dein System-Python (python3)
# keine numpy/pydantic-Pakete hat. Es verwendet stattdessen
# das venv-Environment von Hermes Agent (ist auf EVO-X2 vorinstalliert).
#
# AUSSFÜHRUNG:  bash rsm_phase1.sh
#        oder:  ./rsm_phase1.sh   (nach chmod +x)
# ==========================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

HERMES_PYTHON="/home/hermes/.hermes/hermes-agent/venv/bin/python"

if [ ! -x "$HERMES_PYTHON" ]; then
    echo "❌ FEHLER: Hermes-venv python nicht gefunden: $HERMES_PYTHON"
    exit 1
fi

echo "🚀 RSM Phase 1 — Chirp Generator"
echo ""
echo "Python: $($HERMES_PYTHON --version 2>&1)"
echo "Projekt: $SCRIPT_DIR"
echo ""

"$HERMES_PYTHON" "$SCRIPT_DIR/main.py" --config "$SCRIPT_DIR/config" || {
    echo ""
    echo "❌ Simulation ist mit einem Fehler gescheitert."
    exit 1
}

# Falls alles geklappt hat, Output-Files anzeigen:
if [ -f "$SCRIPT_DIR/outputs/transmitted_waveform.npy" ]; then
    echo ""
    echo "✅ ERFOLG! Ausgabedateien:"
    ls -lh "$SCRIPT_DIR/outputs/"
fi
