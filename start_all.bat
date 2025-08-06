@echo off
REM Start Take-Two Interactive Monitor and Dashboard

echo Starting backend monitoring service...
start "Take-Two Monitor" python monitor.py

echo Starting web dashboard...
start "Take-Two Dashboard" python dashboard.py

echo.
echo Both backend and dashboard are running.
echo Dashboard will be available at: http://localhost:8050
echo.
pause 