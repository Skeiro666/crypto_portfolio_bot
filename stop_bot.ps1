# Stop all running bot instances
# Run this script if you get "Conflict" error

Write-Host "Stopping all Python processes related to the bot..." -ForegroundColor Yellow

# Find and stop python processes running in the crypto_portfolio_bot directory
$processes = Get-Process python -ErrorAction SilentlyContinue | Where-Object {
    $_.Path -like "*miniconda*" -or $_.Path -like "*python*"
}

if ($processes) {
    Write-Host "Found $($processes.Count) Python process(es)" -ForegroundColor Cyan
    
    foreach ($proc in $processes) {
        Write-Host "Stopping process: $($proc.Id) - $($proc.ProcessName)" -ForegroundColor Gray
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
    
    Write-Host "`nAll processes stopped!" -ForegroundColor Green
    Write-Host "You can now start the bot again with: python main.py" -ForegroundColor Yellow
} else {
    Write-Host "No Python processes found." -ForegroundColor Green
}

Write-Host "`nTip: If you still get conflicts, wait 10 seconds and try again." -ForegroundColor Cyan
