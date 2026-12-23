# Baut installer\Ausgabe\OmegaBibel-Setup-<version>.zip. Prüft vorher die Lizenzen (tools\pruefen.py) – bei Funden Abbruch.
# Nimmt NUR Programm-Dateien und freie Daten mit – nichts aus %LOCALAPPDATA%, keine Zusatz-Module.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Projekt = Split-Path -Parent $Root
$Bau = Join-Path $Root "bau"; $Prog = Join-Path $Bau "programm"; $Aus = Join-Path $Root "Ausgabe"
$Version = "1.0." + (Get-Date -Format "yyMMdd")
$py = Join-Path $Projekt ".venv\Scripts\python.exe"; if (-not (Test-Path $py)) { $py = "python" }
& $py (Join-Path $Projekt "tools\pruefen.py")
if ($LASTEXITCODE -ne 0) { throw "Lizenz-Prüfung hat etwas gefunden – nicht gebaut." }
Remove-Item $Bau -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $Prog, $Aus | Out-Null
Copy-Item (Join-Path $Projekt "app") (Join-Path $Prog "app") -Recurse
Get-ChildItem $Prog -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
"omega.py", "LICENSE", "README.md", "QUELLEN.md" | ForEach-Object { Copy-Item (Join-Path $Projekt $_) $Prog }
(Get-Content (Join-Path $Projekt "requirements.txt")) | Where-Object { $_ -notmatch "^pytest" } | Set-Content (Join-Path $Prog "requirements.txt") -Encoding ascii
# uv (Python-Installer von Astral) – feste Version, Prüfsumme kontrolliert (wie bei W)
$uvZip = Join-Path $Bau "uv.zip"
Invoke-WebRequest "https://github.com/astral-sh/uv/releases/download/0.13.5/uv-x86_64-pc-windows-msvc.zip" -OutFile $uvZip -UseBasicParsing
$hash = (Get-FileHash $uvZip -Algorithm SHA256).Hash.ToLower()
if ($hash -ne "a38b8d1902b7cfbc76b423ba1bb456f623f42064cdc72628b6075b89afd1019a") { throw "uv-Prüfsumme stimmt nicht: $hash" }
Expand-Archive $uvZip (Join-Path $Bau "uvtmp") -Force
Copy-Item (Get-ChildItem (Join-Path $Bau "uvtmp") -Recurse -Filter uv.exe | Select-Object -First 1).FullName (Join-Path $Bau "uv.exe")
Remove-Item $uvZip, (Join-Path $Bau "uvtmp") -Recurse -Force
$utf8bom = New-Object System.Text.UTF8Encoding($true)
foreach ($s in "setup.ps1", "deinstallieren.ps1") { [IO.File]::WriteAllText((Join-Path $Bau $s), [IO.File]::ReadAllText((Join-Path $Root $s)), $utf8bom) }
Set-Content (Join-Path $Bau "version.txt") $Version -Encoding ascii
Set-Content (Join-Path $Bau "Installieren.cmd") "@echo off`r`npowershell.exe -NoProfile -ExecutionPolicy Bypass -File `"%~dp0setup.ps1`"`r`npause" -Encoding ascii
$ziel = Join-Path $Aus "OmegaBibel-Setup-$Version.zip"
Remove-Item $ziel -ErrorAction SilentlyContinue
Compress-Archive -Path (Join-Path $Bau "*") -DestinationPath $ziel -Force
Remove-Item $Bau -Recurse -Force
"Fertig: $ziel  ($([math]::Round((Get-Item $ziel).Length / 1MB, 1)) MB, Version $Version)"
