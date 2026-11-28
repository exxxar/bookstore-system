#Requires -RunAsAdministrator
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Runtime = Join-Path $ProjectRoot 'desktop\backend-runtime\bookstore-backend.exe'
$WinSWSource = Join-Path $ProjectRoot 'desktop\service\BookstoreBackend.exe'
$ServiceHome = Join-Path $env:ProgramFiles 'BookstoreBackend'
$DataHome = Join-Path $env:ProgramData 'BookstoreLibrarySystem'
$DbPath = Join-Path $DataHome 'bookstore.db'

Write-Host 'Bookstore Backend Windows Service setup' -ForegroundColor Cyan
if (-not (Test-Path $Runtime)) { throw "Backend executable not found: $Runtime. Run scripts\build_backend_runtime_win.bat first." }
if (-not (Test-Path $WinSWSource)) {
  Write-Host 'WinSW service wrapper is missing. Download WinSW x64 release and save it as:'
  Write-Host $WinSWSource
  Write-Host 'Release page: https://github.com/winsw/winsw/releases' -ForegroundColor Yellow
  throw 'WinSW executable not found. No third-party binary is bundled in this source archive.'
}
New-Item -ItemType Directory -Force -Path $ServiceHome,$DataHome | Out-Null
Copy-Item $Runtime (Join-Path $ServiceHome 'BookstoreBackendRuntime.exe') -Force
Copy-Item $WinSWSource (Join-Path $ServiceHome 'BookstoreBackend.exe') -Force
$ConfigPath = Join-Path $env:APPDATA 'Bookstore Library System\desktop-settings.json'
$existingSecret = $null
if (Test-Path $ConfigPath) { try { $existingSecret = (Get-Content $ConfigPath -Raw | ConvertFrom-Json).secretKey } catch {} }
$secret = if ($existingSecret) { $existingSecret } else { [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(48)).ToLowerInvariant() }
$DbXmlPath = $DbPath.Replace('\','/')
$template = Get-Content (Join-Path $ProjectRoot 'desktop\service\BookstoreBackend.xml.template') -Raw
$template = $template.Replace('${BOOKSTORE_DB}', $DbXmlPath).Replace('${BOOKSTORE_SECRET}', $secret)
$template | Set-Content (Join-Path $ServiceHome 'BookstoreBackend.xml') -Encoding UTF8
# Service wrapper environment is populated in the service XML; install/start.
Push-Location $ServiceHome
try {
  & .\BookstoreBackend.exe install
  if ($LASTEXITCODE -ne 0) { throw 'WinSW install failed' }
  & .\BookstoreBackend.exe start
  if ($LASTEXITCODE -ne 0) { Write-Warning 'Service installed but start did not succeed. Check Windows Services/logs.' }
} finally { Pop-Location }
# Update current-user Desktop config when found; keep unrelated settings.
if (Test-Path $ConfigPath) {
  $cfg = Get-Content $ConfigPath -Raw | ConvertFrom-Json
  $cfg | Add-Member -NotePropertyName dbPath -NotePropertyValue $DbPath -Force
  $cfg | Add-Member -NotePropertyName secretKey -NotePropertyValue $secret -Force
  $cfg | Add-Member -NotePropertyName mode -NotePropertyValue 'local' -Force
  $cfg | Add-Member -NotePropertyName useWindowsService -NotePropertyValue $true -Force
  $cfg | Add-Member -NotePropertyName autoRestartBackend -NotePropertyValue $true -Force
  $cfg | Add-Member -NotePropertyName setupComplete -NotePropertyValue $false -Force
  $cfg | ConvertTo-Json -Depth 20 | Set-Content $ConfigPath -Encoding UTF8
} else {
  $newCfg = @{ mode='local'; apiBase='http://127.0.0.1:8000/api/v1'; remoteApiBase=''; minimizeToTray=$true; launchAtLogin=$false; pythonPath=''; dbPath=$DbPath; setupComplete=$false; autoBackup=$true; backupRetention=10; autoRestartBackend=$true; useWindowsService=$true; secretKey=$secret; updateManifestUrl='' }
  New-Item -ItemType Directory -Force -Path (Split-Path $ConfigPath) | Out-Null
  $newCfg | ConvertTo-Json -Depth 10 | Set-Content $ConfigPath -Encoding UTF8
}
Write-Host "Service installed. Database: $DbPath" -ForegroundColor Green
Write-Host 'Restart Bookstore Desktop and verify the API in Monitor.'
