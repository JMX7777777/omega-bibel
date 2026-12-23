# Omega-Bibel entfernen. Deine Notizen, Markierungen und Lektionen (%LOCALAPPDATA%\OmegaBibel) bleiben erhalten,
# außer du rufst das Skript mit -AllesLoeschen auf.
param([switch]$AllesLoeschen)
$Ziel = Split-Path -Parent $MyInvocation.MyCommand.Path
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like "*$Ziel*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Remove-Item (Join-Path ([Environment]::GetFolderPath("Programs")) "Omega-Bibel.lnk") -Force -ErrorAction SilentlyContinue
Remove-Item "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\OmegaBibel" -Recurse -Force -ErrorAction SilentlyContinue
if ($AllesLoeschen) { Remove-Item (Join-Path $env:LOCALAPPDATA "OmegaBibel") -Recurse -Force -ErrorAction SilentlyContinue }
# Programm-Ordner erst nach dem Ende dieses Skripts löschen (das Skript liegt selbst darin)
Start-Process cmd.exe -ArgumentList "/c timeout /t 2 >nul & rmdir /s /q `"$Ziel`"" -WindowStyle Hidden
Write-Host "Die Omega-Bibel wurde entfernt."
