# Pre-start script: Kill port 3000, then start Next.js dev server
# This ensures a clean state before starting the server
# This script is called by Playwright webServer, so it must start the server and keep it running

$ErrorActionPreference = "Continue"

# Get the directory where this script is located
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$WebDir = Split-Path -Parent $ScriptDir

# Change to web directory
Set-Location $WebDir

# Kill port 3000 if needed
$killPortScript = Join-Path $ScriptDir "kill-port-3000.ps1"
if (Test-Path $killPortScript) {
    & $killPortScript | Out-Null
    Start-Sleep -Seconds 1  # Give port time to be released
}

# Start Next.js dev server (this will block, which is what Playwright expects)
Write-Host "Starting Next.js dev server on port 3000..."
& npm run dev -- -p 3000
