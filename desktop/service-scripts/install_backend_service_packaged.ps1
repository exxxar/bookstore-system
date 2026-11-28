param(
  [Parameter(Mandatory=$true)][string]$RuntimePath,
  [Parameter(Mandatory=$true)][string]$WrapperPath,
  [Parameter(Mandatory=$true)][string]$DatabasePath,
  [Parameter(Mandatory=$true)][string]$SecretKey,
  [string]$ServiceHome = "$env:ProgramFiles\BookstoreBackend"
)
$ErrorActionPreference = 'Stop'
$DataHome = Split-Path -Parent $DatabasePath
New-Item -ItemType Directory -Force -Path $ServiceHome,$DataHome | Out-Null
Copy-Item $RuntimePath (Join-Path $ServiceHome 'BookstoreBackendRuntime.exe') -Force
Copy-Item $WrapperPath (Join-Path $ServiceHome 'BookstoreBackend.exe') -Force
$DbArg = $DatabasePath.Replace('\','/')
$Secret = $SecretKey.Replace('&','&amp;').Replace('<','&lt;').Replace('>','&gt;').Replace('"','&quot;')
$DbXml = $DbArg.Replace('&','&amp;').Replace('<','&lt;').Replace('>','&gt;').Replace('"','&quot;')
$Xml = @"
<service>
  <id>BookstoreBackend</id>
  <name>Bookstore Library System API</name>
  <description>Local API for Bookstore Desktop</description>
  <executable>BookstoreBackendRuntime.exe</executable>
  <arguments>--host 127.0.0.1 --port 8000 --database &quot;$DbXml&quot;</arguments>
  <workingdirectory>%BASE%</workingdirectory>
  <env name="APP_ENV" value="desktop" />
  <env name="APP_DEBUG" value="false" />
  <env name="DEMO_MODE" value="false" />
  <env name="SECRET_KEY" value="$Secret" />
  <env name="DATABASE_URL" value="sqlite:///$DbXml" />
  <startmode>Automatic</startmode>
  <onfailure action="restart" delay="5 sec" />
  <onfailure action="restart" delay="15 sec" />
  <onfailure action="restart" delay="30 sec" />
  <resetfailure>1 hour</resetfailure>
  <stoptimeout>20 sec</stoptimeout>
  <log mode="roll" />
</service>
"@
$Xml | Set-Content (Join-Path $ServiceHome 'BookstoreBackend.xml') -Encoding UTF8
Push-Location $ServiceHome
try {
  & .\BookstoreBackend.exe install
  if ($LASTEXITCODE -ne 0) { throw "WinSW install failed: $LASTEXITCODE" }
  & .\BookstoreBackend.exe start
  if ($LASTEXITCODE -ne 0) { Write-Warning 'Service installed, start failed; inspect service logs.' }
} finally { Pop-Location }
Write-Output "Installed service BookstoreBackend. DB: $DatabasePath"
