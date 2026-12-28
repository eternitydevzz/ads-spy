#!/usr/bin/env bash
# Enciende ADS SPY y la abre en el navegador. Se apaga con Ctrl+C. Uso: bash mac/arrancar.sh
set -euo pipefail

cd "$(dirname "$0")/.."
export PORT="${PORT:-8766}"
URL="http://localhost:$PORT"

if curl -fs "$URL/api/estado" >/dev/null 2>&1; then
  echo "Ya estaba encendida: $URL"
  open "$URL"
  exit 0
fi
[ -x .venv/bin/python ] || { echo "Falta instalarla: bash mac/instalar.sh" >&2; exit 1; }

# Abre el navegador en cuanto la app responde.
(for _ in $(seq 60); do curl -fs "$URL/api/estado" >/dev/null 2>&1 && { open "$URL"; break; }; sleep .5; done) &
exec .venv/bin/python app.py
