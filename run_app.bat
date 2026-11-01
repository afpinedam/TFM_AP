@echo off
setlocal

cd /d "%~dp0"
docker compose up --build

if errorlevel 1 (
    echo.
    echo No se pudo iniciar la aplicacion. Revisa que Docker Desktop este abierto.
    pause
)
