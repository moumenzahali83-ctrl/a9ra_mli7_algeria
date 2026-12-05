@echo off
cd /d "%~dp0"

rem Put your API keys in a file named .env (copy .env.example). It is not replaced by updates.

py -c "import flask, requests, docx, waitress" >nul 2>&1
if errorlevel 1 (
    echo First start: installing what the site needs...
    py -m pip install -r requirements.txt
    if errorlevel 1 goto problem
)

set "OPEN_BROWSER=1"
echo Keep this window open while you use the site. Close it to stop.
py app.py

:problem
echo.
echo The site stopped. If you see an error above, copy it.
pause
