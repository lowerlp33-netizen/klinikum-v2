@echo off
echo Starte Klinikum Hamburg Discord Bot...
echo.

REM Prüfe ob Python installiert ist
python --version >nul 2>&1
if errorlevel 1 (
    echo FEHLER: Python ist nicht installiert oder nicht im PATH!
    echo Bitte installieren Sie Python von https://python.org
    pause
    exit /b 1
)

REM Prüfe ob requirements installiert sind
echo Prüfe Abhängigkeiten...
pip show discord.py >nul 2>&1
if errorlevel 1 (
    echo Installiere Abhängigkeiten...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo FEHLER: Konnte Abhängigkeiten nicht installieren!
        pause
        exit /b 1
    )
)

REM Starte das System (Bot + Web Server)
echo.
echo Klinikum Hamburg System wird gestartet...
echo Web Server: http://localhost:8080
echo Drücken Sie Strg+C um das System zu stoppen.
echo.
python main.py

pause
