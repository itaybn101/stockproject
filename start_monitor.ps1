# Take-Two Interactive Monitor Startup Script
Write-Host "Starting Take-Two Interactive Monitor..." -ForegroundColor Green
Write-Host ""

# Check if Python is installed
try {
    $pythonVersion = python --version
    Write-Host "Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "Error: Python not found. Please install Python 3.8 or higher." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
try {
    pip install -r requirements.txt
    Write-Host "Dependencies installed successfully!" -ForegroundColor Green
} catch {
    Write-Host "Error installing dependencies. Please check your internet connection." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""

# Start monitoring service
Write-Host "Starting monitoring service..." -ForegroundColor Yellow
Start-Process -FilePath "python" -ArgumentList "monitor.py" -WindowStyle Minimized

# Wait a moment for the monitor to start
Start-Sleep -Seconds 3

# Start web dashboard
Write-Host "Starting web dashboard..." -ForegroundColor Yellow
Start-Process -FilePath "python" -ArgumentList "dashboard.py" -WindowStyle Minimized

Write-Host ""
Write-Host "Monitor started successfully!" -ForegroundColor Green
Write-Host "Dashboard will be available at: http://localhost:8050" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C in the terminal windows to stop the services." -ForegroundColor Yellow
Write-Host ""

# Keep the script running
try {
    while ($true) {
        Start-Sleep -Seconds 10
    }
} catch {
    Write-Host "Monitor stopped." -ForegroundColor Yellow
} 