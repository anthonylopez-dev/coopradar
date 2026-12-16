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
# Se usa la interfaz COM porque Set-ScheduledTask falla (0x80070057) con disparadores mensuales.
$servicio = New-Object -ComObject Schedule.Service
$servicio.Connect()
$carpeta = $servicio.GetFolder("\")
$definicion = $carpeta.GetTask($Nombre).Definition
$definicion.Settings.StartWhenAvailable = $true
$definicion.Settings.RunOnlyIfNetworkAvailable = $true
$definicion.Settings.ExecutionTimeLimit = "PT2H"
# 6 = crear o actualizar; 3 = con la sesión interactiva del usuario, como la creó schtasks
$carpeta.RegisterTaskDefinition($Nombre, $definicion, 6, $null, $null, 3) | Out-Null

Write-Output "Tarea '$Nombre' registrada: día 22 de cada mes a las $Hora. Logs en data\logs\."
