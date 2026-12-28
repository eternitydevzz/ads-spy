@echo off
rem Lanza arrancar.ps1 aunque Windows bloquee los scripts (solo esta vez)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0arrancar.ps1"
set RC=%ERRORLEVEL%
pause
exit /b %RC%
