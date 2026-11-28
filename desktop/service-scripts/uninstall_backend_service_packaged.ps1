$ErrorActionPreference = 'SilentlyContinue'
$ServiceHome = Join-Path $env:ProgramFiles 'BookstoreBackend'
if (Test-Path (Join-Path $ServiceHome 'BookstoreBackend.exe')) {
  Push-Location $ServiceHome
  try { & .\BookstoreBackend.exe stop; Start-Sleep -Seconds 2; & .\BookstoreBackend.exe uninstall } finally { Pop-Location }
}
sc.exe stop BookstoreBackend | Out-Null
sc.exe delete BookstoreBackend | Out-Null
