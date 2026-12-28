#!/usr/bin/env bash
# Instala ADS SPY en un Mac con chip Apple. Uso: bash mac/instalar.sh
# Se puede repetir: lo que ya está hecho se salta.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
CLAVE="$HOME/.config/last30days/.env"

paso() { printf '\n== %s\n' "$1"; }
para() { printf '\nNO SE PUEDE SEGUIR: %s\n' "$1" >&2; exit 1; }

[ "$(uname -s)-$(uname -m)" = "Darwin-arm64" ] || para "ADS SPY necesita un Mac con chip Apple (M1 o posterior)."

paso "1/4 Programas"
command -v brew >/dev/null || para "falta Homebrew. Instálalo tú (pide la contraseña del Mac): https://brew.sh"
faltan=()
command -v python3.12 >/dev/null || faltan+=(python@3.12)
command -v ffmpeg >/dev/null || faltan+=(ffmpeg)  # lo usa la transcripción
if [ ${#faltan[@]} -gt 0 ]; then brew install "${faltan[@]}"; else echo "Ya están todos."; fi

paso "2/4 Librerías (.venv, unos 1,2 GB)"
[ -x "$REPO/.venv/bin/python" ] || python3.12 -m venv "$REPO/.venv"
"$REPO/.venv/bin/python" -m pip install --quiet --disable-pip-version-check -r "$REPO/requirements.txt"
echo "Listas."

paso "3/4 Clave de ScrapeCreators"
if [ -n "${SCRAPECREATORS_API_KEY:-}" ] || grep -qsE '^SCRAPECREATORS_API_KEY=.+' "$CLAVE"; then
  echo "Ya está puesta."
else
  mkdir -p "$(dirname "$CLAVE")"
  grep -qs '^SCRAPECREATORS_API_KEY=' "$CLAVE" || printf '\nSCRAPECREATORS_API_KEY=\n' >> "$CLAVE"
  chmod 600 "$CLAVE"
  echo "FALTA: abre el archivo con el comando de abajo y pega tu clave detrás del ="
  echo "  open -e $CLAVE"
fi

paso "4/4 Prueba sin gastar créditos"
cd "$REPO"
.venv/bin/python test_classify.py
.venv/bin/python test_app.py | tail -1

printf '\nHecho. Para abrir la app: bash mac/arrancar.sh\n'
