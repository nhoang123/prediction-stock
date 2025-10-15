# ========================================
# Quick Start Script for Stock Web App
# ========================================

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Stock Prediction Web App - Quick Start" -ForegroundColor Yellow
Write-Host "========================================`n" -ForegroundColor Cyan

# Check Python installation
Write-Host "[1/5] Checking Python..." -ForegroundColor Green
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found! Please install Python 3.11+" -ForegroundColor Red
    exit 1
}

# Check if in correct directory
$expectedPath = "src\web"
$currentPath = (Get-Location).Path

if (-not ($currentPath -match [regex]::Escape($expectedPath))) {
    Write-Host "`n⚠️  Not in correct directory!" -ForegroundColor Yellow
    Write-Host "Changing to web directory..." -ForegroundColor Yellow
    
    # Try to find the correct path
    $projectRoot = $currentPath
    while (-not (Test-Path (Join-Path $projectRoot "src\web\app.py"))) {
        $projectRoot = Split-Path $projectRoot -Parent
        if ([string]::IsNullOrEmpty($projectRoot)) {
            Write-Host "✗ Could not find project root!" -ForegroundColor Red
            exit 1
        }
    }
    
    Set-Location (Join-Path $projectRoot "src\web")
    Write-Host "✓ Changed to: $(Get-Location)" -ForegroundColor Green
}

# Check if app.py exists
Write-Host "`n[2/5] Checking application files..." -ForegroundColor Green
if (Test-Path "app.py") {
    Write-Host "✓ app.py found" -ForegroundColor Green
} else {
    Write-Host "✗ app.py not found!" -ForegroundColor Red
    exit 1
}

if (Test-Path "templates") {
    $templateCount = (Get-ChildItem "templates\*.html").Count
    Write-Host "✓ Found $templateCount templates" -ForegroundColor Green
} else {
    Write-Host "✗ templates folder not found!" -ForegroundColor Red
    exit 1
}

# Install dependencies
Write-Host "`n[3/5] Installing dependencies..." -ForegroundColor Green
Write-Host "This may take a few minutes..." -ForegroundColor Yellow

try {
    pip install --quiet --upgrade pip
    pip install --quiet flask flask-apscheduler sqlalchemy pandas requests
    Write-Host "✓ Dependencies installed" -ForegroundColor Green
} catch {
    Write-Host "⚠️  Warning: Some dependencies may not have installed" -ForegroundColor Yellow
    Write-Host "You can manually install with: pip install -r requirements.txt" -ForegroundColor Yellow
}

# Check database
Write-Host "`n[4/5] Checking database..." -ForegroundColor Green
$dbPath = "..\..\data\stock_data.db"

if (Test-Path $dbPath) {
    $dbSize = (Get-Item $dbPath).Length / 1KB
    Write-Host "✓ Database found ($([math]::Round($dbSize, 2)) KB)" -ForegroundColor Green
    
    # Quick check if database has data
    try {
        $result = python -c "import sqlite3; conn = sqlite3.connect(r'$dbPath'); print(conn.execute('SELECT COUNT(*) FROM stock_clean').fetchone()[0]); conn.close()" 2>$null
        if ($result -gt 0) {
            Write-Host "✓ Database has $result records" -ForegroundColor Green
        } else {
            Write-Host "⚠️  Database is empty! Run crawler first." -ForegroundColor Yellow
        }
    } catch {
        Write-Host "⚠️  Could not verify database content" -ForegroundColor Yellow
    }
} else {
    Write-Host "⚠️  Database not found at: $dbPath" -ForegroundColor Yellow
    Write-Host "Run the crawler module first to create database" -ForegroundColor Yellow
}

# Start application
Write-Host "`n[5/5] Starting web application..." -ForegroundColor Green
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  Server Information" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "📍 URL:          http://localhost:5000" -ForegroundColor White
Write-Host "🏠 Homepage:     http://localhost:5000/" -ForegroundColor White
Write-Host "📊 Dashboard:    http://localhost:5000/dashboard" -ForegroundColor White
Write-Host "🔮 Predictions:  http://localhost:5000/predictions" -ForegroundColor White
Write-Host "ℹ️  About:        http://localhost:5000/about" -ForegroundColor White
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`n⏰ Auto-crawl: Every 6 hours" -ForegroundColor Yellow
Write-Host "⛔ Stop server: Press Ctrl+C`n" -ForegroundColor Red
Write-Host "========================================`n" -ForegroundColor Cyan

# Start Flask app
try {
    python app.py
} catch {
    Write-Host "`n✗ Application crashed!" -ForegroundColor Red
    Write-Host "Error: $_" -ForegroundColor Red
    Write-Host "`nTroubleshooting:" -ForegroundColor Yellow
    Write-Host "1. Check if port 5000 is already in use" -ForegroundColor White
    Write-Host "2. Verify database path in app.py" -ForegroundColor White
    Write-Host "3. Check Python error messages above" -ForegroundColor White
    exit 1
}
