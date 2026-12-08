# Build production frontend bundle and verify backend tests
$ErrorActionPreference = "Stop"

Write-Host "1/2 Building frontend..." -ForegroundColor Cyan
Push-Location frontend
npm ci
npm run build
Pop-Location

Write-Host "2/2 Running backend tests..." -ForegroundColor Cyan
Push-Location backend
.\.venv\Scripts\pytest -v
Pop-Location

Write-Host "Build and verification complete." -ForegroundColor Green
