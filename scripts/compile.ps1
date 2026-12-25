$ErrorActionPreference = 'Stop'
$homePath = $env:MT5_HOME
if (!$homePath) { throw 'Set MT5_HOME to a writable portable MT5 installation' }
$editor = Join-Path $homePath 'metaeditor64.exe'
if (!(Test-Path $editor)) { throw 'MetaEditor not found' }
$out = Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Force $out | Out-Null
$experts = Join-Path $homePath 'MQL5\Experts'
New-Item -ItemType Directory -Force $experts | Out-Null
$src = Join-Path $experts 'XAUUSD_Scalper_V1.mq5'
$ex5 = [IO.Path]::ChangeExtension($src,'.ex5')
$log = Join-Path $out 'compile.log'
Copy-Item "$env:GITHUB_WORKSPACE\src\XAUUSD_Scalper_V1.mq5" $src -Force
Remove-Item $ex5,$log -ErrorAction SilentlyContinue
$p = Start-Process $editor -ArgumentList "/portable /compile:`"$src`" /log:`"$log`"" -PassThru
if (!$p.WaitForExit(180000)) { $p.Kill(); throw 'Compile timed out' }
if (!(Test-Path $log)) { throw 'Missing compiler log' }
$result = Get-Content $log -Raw
Write-Host $result
if (!(Test-Path $ex5) -or $result -notmatch '(?i)\b0 errors?\b') { throw 'Compile not verified' }
Copy-Item $ex5 $out -Force
