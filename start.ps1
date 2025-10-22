# ClickTrader Startup Script
Write-Host "🚀 Starting ClickTrader..." -ForegroundColor Green

# Check if venv exists
if (!(Test-Path ".venv")) {
    Write-Host "❌ Virtual environment not found. Run setup first:" -ForegroundColor Red
    Write-Host "   python -m venv .venv" -ForegroundColor Yellow
    Write-Host "   .\.venv\Scripts\Activate.ps1" -ForegroundColor Yellow
    Write-Host "   pip install -r requirements.txt" -ForegroundColor Yellow
    exit 1
}

# Check if IB Gateway might be running (port 7497 or 7496)
Write-Host "⚠️  Make sure IB Gateway/TWS is running!" -ForegroundColor Yellow
Write-Host "   Paper trading: Port 7497" -ForegroundColor Cyan
Write-Host "   Live trading: Port 7496" -ForegroundColor Red
Write-Host ""

# Start the application
Write-Host "Starting ClickTrader on http://localhost:5000" -ForegroundColor Green
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
Write-Host ""

.\.venv\Scripts\python.exe app_new.py
