<#
.SYNOPSIS
    Registers (or removes) the Windows Task Scheduler job that runs updater.py
    every weekday (Monday-Friday) at 4:00 PM PHT after PSE market close.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\setup_scheduler.ps1
    powershell -ExecutionPolicy Bypass -File .\scripts\setup_scheduler.ps1 -Remove
#>
param(
    [switch]$Remove,
    [string]$TaskName = "PSE_Stock_DSS_Daily_Update",
    [string]$RunTime = "16:00"
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BatchPath = Join-Path $ScriptDir "run_daily_update.bat"

if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Removed scheduled task '$TaskName' (if it existed)." -ForegroundColor Yellow
    exit 0
}

if (-not (Test-Path $BatchPath)) {
    Write-Error "Missing runner script: $BatchPath"
    exit 1
}

$Action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$BatchPath`""
$Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At $RunTime
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Description "Automated weekday 4:00 PM PSE stock price retrieval into test_data.xlsx (CCC181 Stock-DSS)." `
    -Force | Out-Null

Write-Host "Scheduled task '$TaskName' registered successfully!" -ForegroundColor Green
Write-Host "Schedule : Monday-Friday at $RunTime"
Write-Host "Command  : $BatchPath"
Write-Host "Verify   : schtasks /Query /TN `"$TaskName`" /V /FO LIST"
