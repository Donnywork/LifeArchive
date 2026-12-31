@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python life.py start
) else (
    py -3 life.py start
)
if errorlevel 1 (
    pause
    exit /b 1
)
