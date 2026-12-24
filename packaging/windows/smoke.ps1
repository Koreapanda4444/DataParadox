param([string]$Installer,[string]$InstallDirectory="$env:LOCALAPPDATA\Programs\DataParadox-Test",[string]$EvidenceDirectory="$PWD\native-evidence",[switch]$Resume,[switch]$KeepInstalled)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $EvidenceDirectory | Out-Null
$installation = Start-Process -FilePath $Installer -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',"/DIR=`"$InstallDirectory`"","/LOG=`"$EvidenceDirectory\install.log`"") -Wait -PassThru
if ($installation.ExitCode -ne 0) { throw "Installer failed: $($installation.ExitCode)" }
$env:PYTHONHOME = ''
$env:PYTHONPATH = ''
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;$InstallDirectory"
& "$InstallDirectory\DataParadoxCLI.exe" --help | Out-File "$EvidenceDirectory\cli-help.txt"
if ($LASTEXITCODE -ne 0) { throw 'Bundled CLI failed' }
$arguments = @('--acceptance',"`"$EvidenceDirectory`"")
if ($Resume) { $arguments += '--resume' }
$gui = Start-Process -FilePath "$InstallDirectory\DataParadox.exe" -ArgumentList $arguments -PassThru
if (-not $gui.WaitForExit(600000)) { Stop-Process -Id $gui.Id -Force; throw 'Installed GUI acceptance timed out' }
if ($gui.ExitCode -ne 0) { throw "Installed GUI failed: $($gui.ExitCode)" }
$name = if ($Resume) { 'upgrade-acceptance.json' } else { 'acceptance.json' }
$result = Get-Content "$EvidenceDirectory\$name" -Raw | ConvertFrom-Json
if (-not $result.success -or -not $result.frozen) { throw 'Acceptance failed or used host Python' }
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture | ConvertTo-Json | Set-Content "$EvidenceDirectory\windows-os.json"
if (-not $KeepInstalled) {
  $uninstall = Start-Process -FilePath "$InstallDirectory\unins000.exe" -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',"/LOG=`"$EvidenceDirectory\uninstall.log`"") -Wait -PassThru
  if ($uninstall.ExitCode -ne 0 -or (Test-Path "$InstallDirectory\DataParadox.exe")) { throw 'Uninstall failed' }
  if (-not (Test-Path "$EvidenceDirectory\sample.dpx")) { throw 'Uninstall deleted user project' }
}
