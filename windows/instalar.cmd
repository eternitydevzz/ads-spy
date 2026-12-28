@echo off
rem Lanza instalar.ps1 aunque Windows bloquee los scripts (solo esta vez)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1"
set RC=%ERRORLEVEL%
pause
exit /b %RC%
