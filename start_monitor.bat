@echo off
echo Starting Take-Two Interactive Monitor...
echo.
echo Installing dependencies...
pip install -r requirements.txt
echo.
echo Starting monitoring service...
start "Take-Two Monitor" python monitor.py
echo.
echo Starting web dashboard...
start "Take-Two Dashboard" python dashboard.py
echo.
echo Monitor started successfully!
echo Dashboard will be available at: http://localhost
echo.
pause 