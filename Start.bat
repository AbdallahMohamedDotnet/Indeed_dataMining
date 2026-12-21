@echo off
cd /d "%~dp0"
docker compose up --build --wait
if errorlevel 1 (
  echo Start Docker Desktop and check the error above.
  pause
  exit /b 1
)
if not defined DASHBOARD_PORT set DASHBOARD_PORT=8080
start "" "http://localhost:%DASHBOARD_PORT%/"
