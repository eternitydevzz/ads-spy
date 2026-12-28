# Instala ADS SPY en Windows 10 u 11. Uso: doble clic en windows\instalar.cmd
# Se puede repetir: lo que ya está hecho se salta.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$env:PYTHONUTF8 = "1"

$Repo = (Resolve-Path "$PSScriptRoot\..").Path
$Py = "$Repo\.venv\Scripts\python.exe"
$Clave = "$env:USERPROFILE\.config\last30days\.env"

function Paso($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
function Para($t) { Write-Host "`nNO SE PUEDE SEGUIR: $t" -ForegroundColor Red; exit 1 }
function HayPython { cmd /c "py -3.12 -V >nul 2>&1"; $LASTEXITCODE -eq 0 }
function Instalar($id) {
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Para "falta winget. Actualiza «Instalador de aplicación» desde Microsoft Store." }
  winget install --id $id -e --silent --accept-package-agreements --accept-source-agreements
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

if ($env:PROCESSOR_ARCHITECTURE -ne "AMD64") { Para "ADS SPY necesita un Windows de 64 bits con procesador Intel o AMD." }

Paso "1/4 Programas"
if (-not (HayPython)) {
  Instalar "Python.Python.3.12"
  if (-not (HayPython)) { Para "Python 3.12 no responde. Cierra esta ventana, abre otra y repite." }
}
if (-not (Test-Path "$env:SystemRoot\System32\msvcp140.dll") -or -not (Test-Path "$env:SystemRoot\System32\vcruntime140_1.dll")) { Instalar "Microsoft.VCRedist.2015+.x64" }  # lo necesita la IA
Write-Host "Ya están todos."

Paso "2/4 Librerías (.venv, tarda unos minutos)"
if (-not (Test-Path $Py)) { py -3.12 -m venv "$Repo\.venv" }
& $Py -m pip install --quiet --disable-pip-version-check -r "$Repo\requirements.txt"
if ($LASTEXITCODE -ne 0) { Para "no se pudieron instalar las librerías. Mira el error de arriba y repite." }
& $Py -c "import laya, faster_whisper"
if ($LASTEXITCODE -ne 0) { Para "la IA no arranca. Mira el error de arriba." }
Write-Host "Listas."

Paso "3/4 Clave de ScrapeCreators"
$Texto = if (Test-Path $Clave) { [IO.File]::ReadAllText($Clave) } else { "" }
if ($env:SCRAPECREATORS_API_KEY -or $Texto -match "(?m)^SCRAPECREATORS_API_KEY=[^\r\n]+") {
  Write-Host "Ya está puesta."
} else {
  New-Item -ItemType Directory -Force -Path (Split-Path $Clave) | Out-Null
  if ($Texto -notmatch "(?m)^SCRAPECREATORS_API_KEY=") { [IO.File]::AppendAllText($Clave, "`r`nSCRAPECREATORS_API_KEY=`r`n") }
  Write-Host "FALTA: abre el archivo con el comando de abajo y pega tu clave detrás del ="
  Write-Host "  notepad `"$Clave`""
}

Paso "4/4 Prueba sin gastar créditos"
Set-Location $Repo
foreach ($Prueba in "test_classify.py", "test_app.py") {
  & $Py $Prueba
  if ($LASTEXITCODE -ne 0) { Para "falló $Prueba. Mira el error de arriba." }
}

Write-Host "`nHecho. Para abrir la app: doble clic en windows\arrancar.cmd" -ForegroundColor Green
