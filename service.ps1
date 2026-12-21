# Runs Buildbot in the background on Windows, without a window.
#
#   .\service.ps1 install   start now, at every logon, and again within 5 minutes if it ever dies
#   .\service.ps1 remove    stop it and take it out of Task Scheduler
#   .\service.ps1 status    show whether it is running and the last log lines
#
# It is a Task Scheduler task under your own account, not a Windows service, because the
# bot needs your GitHub login, your Claude login and your skills. No admin rights needed.
param([ValidateSet("install", "remove", "status")][string]$Action = "status")

$name = "Buildbot"
$root = $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$log = Join-Path $root "buildbot.log"

function Get-BotProcess {
    Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
        Where-Object { $_.ExecutablePath -eq $python -and $_.CommandLine -like "*bot.py*" }
}

function Stop-Bot {
    Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    # Stopping the task does not end Python, so end it (and any agent it started) directly.
    Get-BotProcess | ForEach-Object { taskkill /PID $_.ProcessId /T /F | Out-Null }
}

switch ($Action) {
    "install" {
        if (-not (Test-Path $python)) { throw "No virtual environment at $python. Follow the Installation steps in the README first." }
        if (-not (Test-Path (Join-Path $root ".env"))) { throw "No .env file. Copy .env.example to .env and fill it in first." }
        Stop-Bot  # two copies of the bot would fight over Telegram's updates
        # conhost --headless gives Python a real console with no window, so the agent's commands open none either.
        $run = New-ScheduledTaskAction -Execute "conhost.exe" -Argument "--headless `"$python`" bot.py" -WorkingDirectory $root
        $triggers = @(
            (New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"),
            # The watchdog: while the bot runs this does nothing (IgnoreNew); if it died, this starts it again.
            (New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5))
        )
        $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable
        Register-ScheduledTask -TaskName $name -Action $run -Trigger $triggers -Settings $settings -Force | Out-Null
        Start-ScheduledTask -TaskName $name
        Start-Sleep -Seconds 5
        if (Get-BotProcess) { "Buildbot is running in the background. Log: $log" }
        else { "Buildbot did not stay running. Check $log, or run 'python bot.py' to see the error." }
    }
    "remove" {
        Stop-Bot
        Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
        "Buildbot is stopped and removed from Task Scheduler."
    }
    "status" {
        $task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
        if ($task) { "Installed: yes" } else { "Installed: no" }
        if (Get-BotProcess) { "Running: yes" } else { "Running: no" }
        if (Test-Path $log) { "`nLast log lines:"; Get-Content $log -Tail 15 }
    }
}
