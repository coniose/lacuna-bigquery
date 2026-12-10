# Registers a daily Windows scheduled task on this machine (Skynet) that runs run.ps1.
# Run once, in a normal PowerShell (no admin needed), from the project folder:
#   powershell -ExecutionPolicy Bypass -File .\register_daily.ps1
# Remove later with:  Unregister-ScheduledTask -TaskName "Lacuna BigQuery diario" -Confirm:$false
$dir = (Get-Location).Path
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$dir\run.ps1`" *> `"$dir\last_run.log`"" `
    -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -Daily -At 7:00am
# StartWhenAvailable: if Skynet was off at 07:00, it runs as soon as it is back on.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName "Lacuna BigQuery diario" -Action $action -Trigger $trigger -Settings $settings `
    -Description "Coleta diaria do YouTube para o BigQuery (lacuna-bigquery)" | Out-Null
Write-Host "Tarefa 'Lacuna BigQuery diario' registrada: todo dia as 07:00, log em $dir\last_run.log" -ForegroundColor Green
