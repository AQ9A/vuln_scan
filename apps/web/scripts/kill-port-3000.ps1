# Kill processes listening on TCP port 3000 (Windows)
# Used to ensure a clean state before starting Next.js dev server

$ErrorActionPreference = "Continue"

Write-Host "Checking for processes on TCP port 3000..."

# Get processes listening on port 3000 using netstat
$netstatOutput = netstat -ano | Select-String "LISTENING" | Select-String ":3000\s"

if ($netstatOutput) {
    $processIds = @()
    foreach ($line in $netstatOutput) {
        # Extract PID (last column)
        $processId = ($line -split '\s+')[-1]
        if ($processId -match '^\d+$') {
            $processIds += [int]$processId
        }
    }
    
    # Remove duplicates
    $processIds = $processIds | Sort-Object -Unique
    
    if ($processIds.Count -gt 0) {
        Write-Host "Found $($processIds.Count) process(es) on port 3000: $($processIds -join ', ')"
        
        foreach ($processId in $processIds) {
            try {
                $process = Get-Process -Id $processId -ErrorAction Stop
                Write-Host "Stopping process: $processId ($($process.ProcessName))"
                Stop-Process -Id $processId -Force -ErrorAction Stop
                Write-Host "  -> Stopped"
            } catch {
                Write-Host "  -> Warning: Could not stop process $processId ($($_.Exception.Message))"
            }
        }
        
        # Wait a moment for ports to be released
        Start-Sleep -Seconds 1
        
        # Verify port is free
        $stillListening = netstat -ano | Select-String "LISTENING" | Select-String ":3000\s"
        if ($stillListening) {
            Write-Host "Warning: Port 3000 may still be in use"
        } else {
            Write-Host "Port 3000 is now free"
        }
    } else {
        Write-Host "No processes found on port 3000"
    }
} else {
    Write-Host "Port 3000 is free (no processes found)"
}
