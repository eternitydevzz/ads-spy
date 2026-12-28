#!/usr/bin/env bash
# Baja la última versión de ADS SPY y sus librerías. Tus datos no se tocan. Uso: bash mac/actualizar.sh
set -euo pipefail

cd "$(dirname "$0")/.."
git pull --ff-only
.venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt
echo "Hecho. Si la app estaba encendida, apágala con Ctrl+C y vuelve a arrancarla."
