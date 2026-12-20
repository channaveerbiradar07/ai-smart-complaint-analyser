@echo off
title AI Smart Complaint Analyser 2.0 (Mobile + PC)
cd /d "%~dp0"

if not exist ".venv\Scripts\streamlit.exe" (
    echo Creating Python virtual environment and installing packages...
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install --upgrade pip
    .venv\Scripts\pip.exe install -r requirements.txt
)

echo Starting AI Smart Complaint Analyser 2.0 for PC and Mobile (same Wi-Fi)...
echo Look for the "Network URL" below and open that URL in your phone's browser.
echo Keep this window open while using the website. Press Ctrl+C to stop.
echo.
".venv\Scripts\streamlit.exe" run app.py --server.address 0.0.0.0 --server.port 8501
pause
