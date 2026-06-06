#!/usr/bin/env bash
# ==========================================================
# RSM Phase B — Start-Skript
# ==========================================================
# Startet Phase B mit dem Hermes-venv-Python und generiert
# den Demo-Plot.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_PYTHON="/home/hermes/.hermes/hermes-agent/venv/bin/python"

if [ ! -x "$HERMES_PYTHON" ]; then
    echo "❌ FEHLER: Hermes-venv python nicht gefunden: $HERMES_PYTHON"
    exit 1
fi

echo "🚀 RSM Phase B — Geometry Demo"
echo ""
echo "Python Version: $($HERMES_PYTHON --version 2>&1)"
echo "Projekt-Ordner: $SCRIPT_DIR"
echo ""

# --- Phase B Simulation ausführen ---
"$HERMES_PYTHON" "$SCRIPT_DIR/main.py" --config "$SCRIPT_DIR/config"

# --- Abfrage ob Demo-Plot generiert werden soll ---
if [ -f "$SCRIPT_DIR/demo_plot.py" ]; then
    echo ""
    echo "🖼️  Generiere Demo-Plot..."
    "$HERMES_PYTHON" "$SCRIPT_DIR/demo_plot.py"
fi

echo ""
echo "✅ Phase B abgeschlossen. Ausgabedateien:"
ls -lh "$SCRIPT_DIR/outputs/" | tail -n +2
