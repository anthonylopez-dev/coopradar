# Registra en el Programador de tareas de Windows la ejecución mensual de Coop Radar
# (python -m coopradar mensual) el día 22 a las 08:17, hora de Ecuador (13:17 UTC).
# Se ejecuta una vez, desde PowerShell, con el usuario que tiene la sesión de gh y git.
param(
    [string]$Python = "$env:USERPROFILE\miniforge3\envs\coopradar\python.exe",
    [string]$Nombre = "Coop Radar - pipeline mensual",
    [string]$Hora = "08:17"
)

if (-not (Test-Path $Python)) {
    throw "No existe $Python. Indica el Python del entorno coopradar con -Python."
}

schtasks /Create /TN $Nombre /TR "`"$Python`" -m coopradar mensual" /SC MONTHLY /D 22 /ST $Hora /F | Out-Null
if ($LASTEXITCODE -ne 0) { throw "schtasks no pudo crear la tarea" }

# Si el equipo está apagado el día 22, la tarea corre apenas vuelva a estar disponible.
$tarea = Get-ScheduledTask -TaskName $Nombre
$tarea.Settings.StartWhenAvailable = $true
$tarea.Settings.RunOnlyIfNetworkAvailable = $true
$tarea.Settings.ExecutionTimeLimit = "PT2H"
Set-ScheduledTask -InputObject $tarea | Out-Null

Write-Output "Tarea '$Nombre' registrada: día 22 de cada mes a las $Hora. Logs en data\logs\."
