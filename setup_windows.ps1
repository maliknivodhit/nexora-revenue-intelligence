$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

Write-Host ''
Write-Host '  NEXORA REVENUE INTELLIGENCE' -ForegroundColor Cyan
Write-Host '  Windows setup and launch' -ForegroundColor DarkGray
Write-Host ''

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Write-Host '[1/4] Creating virtual environment...' -ForegroundColor Cyan
    py -m venv .venv
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
} else {
    Write-Host '[1/4] Existing virtual environment found.' -ForegroundColor Green
}

Write-Host '[2/4] Installing/updating project dependencies...' -ForegroundColor Cyan
& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt

if (-not (Test-Path '.env')) {
    Write-Host '[3/4] Creating your private .env file...' -ForegroundColor Cyan
    Copy-Item '.env.example' '.env'
    Start-Process notepad.exe -ArgumentList (Join-Path $PSScriptRoot '.env') -Wait
    Write-Host 'Save DATABASE_URL and GEMINI_API_KEY in .env before continuing.' -ForegroundColor Yellow
    Read-Host 'Press Enter after saving .env'
} else {
    Write-Host '[3/4] Existing .env found; it will not be overwritten.' -ForegroundColor Green
}

$envContent = Get-Content '.env' -Raw
if ($envContent -notmatch '(?m)^DATABASE_URL\s*=\s*[^\r\n]+') {
    throw 'DATABASE_URL is missing from .env. Add your Neon connection string and run this script again.'
}

Write-Host '[4/4] Starting NEXORA...' -ForegroundColor Cyan
& $python -m streamlit run app.py
