# Baja la última versión de ADS SPY y sus librerías. Tus datos no se tocan.
Set-Location "$PSScriptRoot\.."
git pull --ff-only
if ($LASTEXITCODE -ne 0) { Write-Host "No se pudo bajar la versión nueva. Mira el error de arriba." -ForegroundColor Red; exit 1 }
& ".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "Fallaron las librerías. Repite windows\instalar.cmd" -ForegroundColor Red; exit 1 }
Write-Host "Hecho. Si la app estaba encendida, ciérrala y vuelve a arrancarla."
