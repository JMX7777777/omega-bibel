# Omega-Bibel – Installation (nur Windows-Bordmittel + uv, keine Admin-Rechte nötig)
# Kopiert das Programm nach %LOCALAPPDATA%\Programs\OmegaBibel, holt Python (uv) und die Bausteine,
# legt „Omega-Bibel“ im Startmenü an und trägt die App unter Einstellungen → Apps ein.
param([string]$Ziel = "", [switch]$Test)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Quelle = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Ziel) { $Ziel = Join-Path $env:LOCALAPPDATA "Programs\OmegaBibel" }
$Version = (Get-Content (Join-Path $Quelle "version.txt") -ErrorAction SilentlyContinue) -join ""
function Schritt($t) { Write-Host "  $t" }
try {
    Write-Host "Omega-Bibel $Version wird installiert nach: $Ziel"
    # laufende Omega-Bibel aus diesem Ordner beenden, sonst sind Dateien gesperrt
    Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like "*$Ziel*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Schritt "Programm-Dateien werden kopiert …"
    New-Item -ItemType Directory -Force $Ziel | Out-Null
    foreach ($alt in "app", "omega.py") { Remove-Item (Join-Path $Ziel $alt) -Recurse -Force -ErrorAction SilentlyContinue }
    Copy-Item (Join-Path $Quelle "programm\*") $Ziel -Recurse -Force
    Copy-Item (Join-Path $Quelle "deinstallieren.ps1") $Ziel -Force
    Schritt "Python wird vorbereitet (einmalig, etwa 1–3 Minuten) …"
    $uv = Join-Path $Quelle "uv.exe"
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $Ziel "python"; $env:UV_CACHE_DIR = Join-Path $Ziel "uv-cache"; $env:UV_LINK_MODE = "copy"
    $env:UV_PYTHON_PREFERENCE = "only-managed"      # eigenes Python im Programm-Ordner, unabhängig von anderen Installationen
    $ErrorActionPreference = "Continue"             # uv schreibt normale Meldungen nach stderr – PowerShell 5.1 hielte das für Fehler
    & $uv venv --allow-existing --python "3.12" (Join-Path $Ziel ".venv") *> $null
    $ok = $LASTEXITCODE -eq 0
    $ErrorActionPreference = "Stop"
    if (-not $ok) { throw "Python konnte nicht eingerichtet werden (Internet?)." }
    Schritt "Bausteine werden geladen …"
    $ErrorActionPreference = "Continue"
    & $uv pip install --python (Join-Path $Ziel ".venv\Scripts\python.exe") -r (Join-Path $Ziel "requirements.txt") *> $null
    $ok = $LASTEXITCODE -eq 0
    $ErrorActionPreference = "Stop"
    if (-not $ok) { throw "Bausteine konnten nicht geladen werden (Internet?)." }
    Remove-Item (Join-Path $Ziel "uv-cache") -Recurse -Force -ErrorAction SilentlyContinue
    if ($Test) { Schritt "Test-Modus: keine Verknüpfung, kein Eintrag in Apps."; Write-Host "Fertig."; exit 0 }
    Schritt "Verknüpfung im Startmenü wird angelegt …"
    $sh = New-Object -ComObject WScript.Shell
    $lnk = $sh.CreateShortcut((Join-Path ([Environment]::GetFolderPath("Programs")) "Omega-Bibel.lnk"))
    $lnk.TargetPath = Join-Path $Ziel ".venv\Scripts\pythonw.exe"; $lnk.Arguments = '"' + (Join-Path $Ziel "omega.py") + '"'
    $lnk.WorkingDirectory = $Ziel; $lnk.Description = "Omega-Bibel – freie Bibel offline"; $lnk.IconLocation = (Join-Path $Ziel "app\omega.ico") + ",0"; $lnk.Save()
    $key = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\OmegaBibel"
    New-Item $key -Force | Out-Null
    $un = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + (Join-Path $Ziel "deinstallieren.ps1") + '"'
    @{ DisplayName = "Omega-Bibel"; DisplayVersion = $Version; Publisher = "Omega-Bibel"; InstallLocation = $Ziel
       UninstallString = $un; DisplayIcon = (Join-Path $Ziel "app\omega.ico"); NoModify = 1; NoRepair = 1 }.GetEnumerator() | ForEach-Object { Set-ItemProperty $key $_.Key $_.Value }
    Write-Host "Fertig! „Omega-Bibel“ steht jetzt im Startmenü."
} catch {
    Write-Host "Die Installation hat nicht geklappt: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
