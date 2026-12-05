@echo off
cd /d "%~dp0"
py -c "import flask, requests, docx" >nul 2>&1 || py -m pip install -r requirements.txt
py check_gemini.py
pause
