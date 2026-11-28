#Requires -RunAsAdministrator
$ErrorActionPreference='Stop'
$ServiceHome=Join-Path $env:ProgramFiles 'BookstoreBackend'
$ServiceExe=Join-Path $ServiceHome 'BookstoreBackend.exe'
if(Test-Path $ServiceExe){Push-Location $ServiceHome;try{& .\BookstoreBackend.exe stop; & .\BookstoreBackend.exe uninstall}finally{Pop-Location}}
Write-Host 'Service removed. Data folder is preserved:'
Write-Host (Join-Path $env:ProgramData 'BookstoreLibrarySystem')
