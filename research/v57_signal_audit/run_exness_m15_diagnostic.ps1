$ErrorActionPreference='Stop'
$root=$env:GITHUB_WORKSPACE
$mt5=$env:MT5_HOME
if(-not $mt5 -or -not (Test-Path (Join-Path $mt5 'terminal64.exe'))){throw 'Missing MT5 terminal'}
$editor=Join-Path $mt5 'metaeditor64.exe'
$terminal=Join-Path $mt5 'terminal64.exe'
$source=Join-Path $root 'research/v57_signal_audit'
$results=Join-Path $root 'output/v57-diagnostic'
New-Item -ItemType Directory -Path $results -Force | Out-Null
$files=@(
 @{name='XAUUSD_MTF_V5_7_Diagnostic.mq5';destination='Indicators'},
 @{name='V57_Diagnostic_Driver.mq5';destination='Experts'}
)
foreach($item in $files){
 $targetDir=Join-Path $mt5 ('MQL5/'+$item.destination)
 New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
 $target=Join-Path $targetDir $item.name
 $binary=[IO.Path]::ChangeExtension($target,'.ex5')
 $compileLog=Join-Path $results ($item.name+'.log')
 Copy-Item (Join-Path $source $item.name) $target -Force
 Remove-Item $binary,$compileLog -Force -ErrorAction SilentlyContinue
 $proc=Start-Process $editor -ArgumentList ('/portable /compile:"'+$target+'" /log:"'+$compileLog+'"') -PassThru
 if(-not $proc.WaitForExit(180000)){$proc.Kill();throw 'MetaEditor timed out'}
 if(!(Test-Path $compileLog) -or !(Test-Path $binary) -or (Get-Content $compileLog -Raw) -notmatch '(?i)\b0 errors?\b'){
  if(Test-Path $compileLog){Get-Content $compileLog}
  throw "MQL5 compilation failed: $($item.name)"
 }
}
# The restored Exness custom symbol must have been registered by the native-state audit.
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){
 throw 'HFM demo-only tester credentials are not configured'
}
$ini=Join-Path $env:RUNNER_TEMP 'v57-diagnostic-smoke.ini'
$report=Join-Path $mt5 'v57-diagnostic-smoke.htm'
Remove-Item $report -Force -ErrorAction SilentlyContinue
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
[Tester]
Expert=V57_Diagnostic_Driver.ex5
Symbol=XAUUSD_EXNESS
Period=M15
Model=4
Optimization=0
FromDate=2026.09.14
ToDate=2026.09.18
Deposit=1000000
Currency=IDR
Leverage=1000
Report=v57-diagnostic-smoke.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
Set-Content -Path $ini -Value $config -Encoding Unicode
$testProcess=$null
try {
 $testProcess=Start-Process $terminal -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 $deadline=(Get-Date).AddMinutes(25)
 while(-not $testProcess.HasExited -and (Get-Date) -lt $deadline){Start-Sleep -Seconds 10;$testProcess.Refresh()}
 if(-not $testProcess.HasExited){throw 'V5.7 Exness M15 tester timed out'}
 if(!(Test-Path $report) -or (Get-Item $report).Length -lt 1000){throw 'Tester report missing or empty'}
 $common=Join-Path $env:APPDATA 'MetaQuotes/Terminal/Common/Files'
 $eventFiles=@()
 if(Test-Path $common){$eventFiles=@(Get-ChildItem -Path $common -Filter 'V57_events_XAUUSD_EXNESS_*.csv' -File)}
 if($eventFiles.Count -eq 0){throw "Tester generated no V5.7 event log at $common"}
 $latest=$eventFiles | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
 Copy-Item $latest.FullName (Join-Path $results 'events.csv') -Force
 $events=Import-Csv (Join-Path $results 'events.csv')
 $analyzer=Join-Path $source 'analyze_v57_events.py'
 & python $analyzer (Join-Path $results 'events.csv') | Set-Content (Join-Path $results 'events-summary.json') -Encoding utf8
 if($LASTEXITCODE -ne 0){throw 'Event analyzer failed'}
 $evidence=[ordered]@{
  status='MT5_RESEARCH_SMOKE_FINISHED'
  symbol='XAUUSD_EXNESS'; timeframe='M15'; model_requested=4
  window='2026-09-14 to 2026-09-18'; tester_report_present=$true
  event_rows=@($events).Count; read_only_no_orders=$true
  executed_by='V57_Diagnostic_Driver'; source='Exness imported native custom ticks'
  profit_factor_computed=$false
 }
 $evidence|ConvertTo-Json|Set-Content (Join-Path $results 'smoke-status.json') -Encoding utf8
 Write-Host ("V57_EXNESS event_rows="+@($events).Count+" report_present=true")
} finally {
 if($testProcess -and -not $testProcess.HasExited){Stop-Process -Id $testProcess.Id -Force -ErrorAction SilentlyContinue}
 Remove-Item $ini,$report -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
