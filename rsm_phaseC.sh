#!/usr/bin/env bash
# RSM Propagation Simulation — Phase C Finale Hackathon-Demo
# Dieses Skript startet den kompletten Phase-C-Pipeline + Plot-Generierung.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "  RSM Propagation Simulation — Phase C"
echo "  Finale Hackathon-Demo"
echo "=========================================="
echo ""

# Python-Interpreter aus Hermes-Venv verwenden (wo numpy/pydantic vorhanden sind)
VENV_PYTHON="/home/hermes/.hermes/hermes-agent/venv/bin/python"

if ! command -v "$VENV_PYTHON" &> /dev/null; then
    echo "❌ Python im Hermes-Venv nicht gefunden: $VENV_PYTHON"
    exit 1
fi

echo "🐍 Verwende: $(python3 --version 2>&1)"
echo ""

# Config validieren (statisch prüfen)
CONFIG_DIR="config"
echo "📋 Prüfung Config-Verzeichnis: $CONFIG_DIR/"
for f in signal simulation trajectory array receiver; do
    if [[ -f "$CONFIG_DIR/${f}.yaml" ]]; then
        echo "   ✅ ${f}.yaml vorhanden"
    else
        echo "   ❌ ${f}.yaml fehlt!"
        exit 1
    fi
done
echo ""

# Phase C ausführen
echo "=========================================="
echo "  Starte Phase-C-Simulation..."
echo "=========================================="
echo ""

"$VENV_PYTHON" main.py --config config --phase C

echo ""
echo "✅ Phase-C-Simulation abgeschlossen!"

# Plots generieren
echo ""
echo "=========================================="
echo "  Generiere Demoplots..."
echo "=========================================="
echo ""

if [[ -f "final_demo_plot.py" ]]; then
    "$VENV_PYTHON" final_demo_plot.py
else
    echo "⚠️  final_demo_plot.py nicht gefunden — Plots übersprungen"
fi

echo ""
echo "=========================================="
echo "  Output-Übersicht:"
echo "=========================================="
if [[ -d "outputs" ]]; then
    ls -lh outputs/ | awk '{print $9, "(" $5 ")"}'
else
    echo "   Kein outputs/ Verzeichnis gefunden!"
fi

echo ""
echo "=========================================="
echo "  ✅ Phase C Demo komplett abgeschlossen!"
echo "=========================================="
