$ErrorActionPreference='Stop'
$base=Join-Path $env:GITHUB_WORKSPACE 'research/v57_signal_audit'
$terminalRoot=$env:MT5_HOME
$editor=Join-Path $terminalRoot 'metaeditor64.exe'
$terminal=Join-Path $terminalRoot 'terminal64.exe'
$output=Join-Path $env:GITHUB_WORKSPACE 'output/v57-calendar'
New-Item -ItemType Directory -Path $output -Force|Out-Null
if(!(Test-Path $editor) -or !(Test-Path $terminal)){throw 'MT5 not available'}
$src=Join-Path $base 'V57_P2_Calendar_Export.mq5'
$target=Join-Path $terminalRoot 'MQL5/Scripts/V57_P2_Calendar_Export.mq5'
$ex5=[IO.Path]::ChangeExtension($target,'.ex5')
$log=Join-Path $output 'calendar-compile.log'
Copy-Item $src $target -Force
Remove-Item $ex5,$log -Force -ErrorAction SilentlyContinue
$proc=Start-Process $editor -ArgumentList ('/portable /compile:"'+$target+'" /log:"'+$log+'"') -PassThru
if(!$proc.WaitForExit(180000)){$proc.Kill();throw 'MetaEditor timeout'}
if(!(Test-Path $ex5) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){
 Get-Content $log
 throw 'Historical MT5 calendar exporter compile failed'
}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'Missing demo login'}
$common=Join-Path $env:APPDATA 'MetaQuotes/Terminal/Common/Files'
$status=Join-Path $common 'V57_P2_mt5_calendar_status.csv'
$archive=Join-Path $common 'V57_P2_mt5_usd_high_2025_03_server_time.csv'
Remove-Item $status,$archive -Force -ErrorAction SilentlyContinue
$ini=Join-Path $env:RUNNER_TEMP 'v57_calendar_demo.ini'
$config=@"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=HFMarketsGlobal-Demo4
KeepPrivate=0
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
[StartUp]
Script=V57_P2_Calendar_Export
Symbol=EURUSD
Period=M15
ShutdownTerminal=1
"@
Set-Content $ini $config -Encoding Unicode
$run=$null
try{
 $run=Start-Process $terminal -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 $deadline=(Get-Date).AddMinutes(7)
 while(-not $run.HasExited -and (Get-Date) -lt $deadline){Start-Sleep -Seconds 5;$run.Refresh()}
 if(-not $run.HasExited){Stop-Process -Id $run.Id -Force -ErrorAction SilentlyContinue}
 if(!(Test-Path $status)){throw 'No calendar status export; the demo terminal did not run script'}
 Copy-Item $status (Join-Path $output 'calendar-status.csv') -Force
 $result=Import-Csv $status|Select-Object -First 1
 Write-Host "P2_NEWS_ARCHIVE status=$($result.status) total=$($result.result_count) high=$($result.high_count)"
 if($result.status -ne 'SERVER_TIME_ARCHIVE_CREATED_NEEDS_HISTORICAL_DST_CONVERSION' -or [int]$result.high_count -lt 1){
  throw 'Full calendar archive unavailable, do not use a silent news filter fallback'
 }
 if(!(Test-Path $archive)){throw 'No high-impact USD archive written'}
 Copy-Item $archive (Join-Path $output 'calendar-server-time.csv') -Force
}finally{
 Remove-Item $ini -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
