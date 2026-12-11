@echo off
cd /d "%~dp0"
echo Starting the Yalla website... keep this window open.
python server.py
echo.
echo The server stopped. If you see an error above, send it.
pause
