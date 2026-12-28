# Enciende ADS SPY y la abre en el navegador. Se apaga con Ctrl+C o cerrando la ventana.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
Set-Location "$PSScriptRoot\.."
$env:PYTHONUTF8 = "1"
if (-not $env:PORT) { $env:PORT = "8766" }
$Url = "http://localhost:$env:PORT"

function Responde { try { Invoke-RestMethod "http://127.0.0.1:$env:PORT/api/estado" -TimeoutSec 2 | Out-Null; $true } catch { $false } }

if (Responde) { Write-Host "Ya estaba encendida: $Url"; Start-Process $Url; exit 0 }
if (-not (Test-Path ".venv\Scripts\python.exe")) { Write-Host "Falta instalarla: doble clic en windows\instalar.cmd" -ForegroundColor Red; exit 1 }

$App = Start-Process ".venv\Scripts\python.exe" "app.py" -NoNewWindow -PassThru
try {
  # Abre el navegador en cuanto la app responde.
  for ($i = 0; $i -lt 60 -and -not $App.HasExited; $i++) {
    if (Responde) { Start-Process $Url; break }
    Start-Sleep -Milliseconds 500
  }
  $App.WaitForExit()
} finally {
  if (-not $App.HasExited) { $App.Kill() }
}
