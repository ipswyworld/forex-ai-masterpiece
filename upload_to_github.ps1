# GitHub Upload Helper Script

$repoUrl = Read-Host -Prompt "Enter your GitHub Repository URL (e.g., https://github.com/ipswyworld/forex-ai-masterpiece.git)"

if (-not $repoUrl) {
    Write-Host "Error: No URL provided." -ForegroundColor Red
    exit
}

Write-Host "Initializing Git..." -ForegroundColor Cyan
git init

Write-Host "Adding files..." -ForegroundColor Cyan
git add .

Write-Host "Creating initial commit..." -ForegroundColor Cyan
git commit -m "Initial commit: Multi-Strategy Forex Trading Platform"

Write-Host "Setting main branch..." -ForegroundColor Cyan
git branch -M main

Write-Host "Connecting to remote..." -ForegroundColor Cyan
git remote add origin $repoUrl

Write-Host "Pushing to GitHub..." -ForegroundColor Cyan
git push -u origin main

Write-Host "`nDone! Your Masterpiece is live." -ForegroundColor Green
pause
