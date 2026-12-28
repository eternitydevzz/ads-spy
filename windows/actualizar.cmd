@echo off
rem Lanza actualizar.ps1 aunque Windows bloquee los scripts (solo esta vez)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0actualizar.ps1"
set RC=%ERRORLEVEL%
pause
exit /b %RC%
