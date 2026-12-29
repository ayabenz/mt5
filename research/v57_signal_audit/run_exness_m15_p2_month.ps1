$ErrorActionPreference='Stop'
$root=$env:GITHUB_WORKSPACE
$mt5=$env:MT5_HOME
if(-not $mt5 -or -not (Test-Path (Join-Path $mt5 'terminal64.exe'))){throw 'Missing MT5 terminal'}
$editor=Join-Path $mt5 'metaeditor64.exe'
$terminal=Join-Path $mt5 'terminal64.exe'
$source=Join-Path $root 'research/v57_signal_audit'
$results=Join-Path $root 'output/v57-p2-month'
New-Item -ItemType Directory -Path $results -Force | Out-Null
$files=@(
 @{name='XAUUSD_MTF_V5_7_P0_EventReplay.mq5';destination='Indicators'},
 @{name='V57_P2_AsOfCapture.mq5';destination='Experts'}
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
$ini=Join-Path $env:RUNNER_TEMP 'v57-p2-month.ini'
$report=Join-Path $mt5 'v57-p2-month.htm'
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
Expert=V57_P2_AsOfCapture.ex5
Symbol=XAUUSD_EXNESS
Period=M15
Model=4
Optimization=0
FromDate=2025.03.01
ToDate=2025.03.31
Deposit=10000
Currency=USD
Leverage=1000
Report=v57-p2-month.htm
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
 if(Test-Path $common){$eventFiles=@(Get-ChildItem -Path $common -Filter 'V57_P0_events_XAUUSD_EXNESS_*.csv' -File)}
 if($eventFiles.Count -eq 0){throw "Tester generated no V5.7 event log at $common"}
 $latest=$eventFiles | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
 Copy-Item $latest.FullName (Join-Path $results 'events.csv') -Force
 $events=Import-Csv (Join-Path $results 'events.csv')
 $analyzer=Join-Path $source 'validate_v57_p0_events.py'
 & python $analyzer (Join-Path $results 'events.csv') | Set-Content (Join-Path $results 'events-summary.json') -Encoding utf8
 if($LASTEXITCODE -ne 0){throw 'P0 event ordering and linkage validation failed'}
 $tickCaptures=@(Get-ChildItem $common -Filter 'V57_P2_ticks_XAUUSD_EXNESS.csv' -File)
 $metadataFiles=@(Get-ChildItem $common -Filter 'V57_P2_meta_XAUUSD_EXNESS.csv' -File)
 if($tickCaptures.Count -ne 1 -or $metadataFiles.Count -ne 1){throw 'P1 tick/metadata recorder output missing'}
 $ticksPath=$tickCaptures[0].FullName
 $metaPath=$metadataFiles[0].FullName
 $asof=@(Get-ChildItem $common -Filter 'V57_P2_asof_XAUUSD_EXNESS.csv' -File)
 if($asof.Count -ne 1){throw 'P2 as-of source missing'}
 Copy-Item $asof[0].FullName (Join-Path $results 'asof.csv') -Force
 $replay=Join-Path $source 'replay_v57_p2_asof.py'
 & python $replay --ticks $ticksPath --asof (Join-Path $results 'asof.csv') --oracle-events (Join-Path $results 'events.csv') --report (Join-Path $results 'parity.json') --replayed-events (Join-Path $results 'replayed-parity.csv') --mode parity --point 0.01
 if($LASTEXITCODE -ne 0){throw 'P2 parity runner failed'}
 & python $replay --ticks $ticksPath --asof (Join-Path $results 'asof.csv') --oracle-events (Join-Path $results 'events.csv') --report (Join-Path $results 'backfill.json') --replayed-events (Join-Path $results 'replayed-full.csv') --mode full --point 0.01
 if($LASTEXITCODE -ne 0){throw 'P2 full backfill runner failed'}
 & python (Join-Path $source 'verify_v57_p2_price_parity.py') --replay (Join-Path $results 'replayed-parity.csv') --oracle (Join-Path $results 'events.csv') --report (Join-Path $results 'level-parity.json') --tolerance 0.00501
 if($LASTEXITCODE -ne 0){throw 'P2 exact closed-bar and price-level parity check failed'}
 $parity=Get-Content (Join-Path $results 'parity.json') -Raw|ConvertFrom-Json
 Write-Host "P2_PARITY matched=$($parity.parity.matched) missing=$($parity.parity.missing) extra=$($parity.parity.extra) backfilled=$($parity.backfilled_m5_snapshots)"
 $barAudit=Join-Path $source 'audit_tick_m5.py'
 & python $barAudit --ticks $ticksPath --report (Join-Path $results 'm5-audit.json')
 if($LASTEXITCODE -ne 0){throw 'P1 tick-to-M5 integrity validation failed'}
 $riskCaptures=@(Get-ChildItem $common -Filter 'V57_P2_risk_XAUUSD_EXNESS.csv' -File)
 if($riskCaptures.Count -ne 1){throw 'Missing time-varying MQL5 risk and margin sample export'}
 $riskPath=$riskCaptures[0].FullName
 $sim=Join-Path $source 'simulate_p1_fills.py'
 & python $sim --ticks $ticksPath --events (Join-Path $results 'events.csv') --metadata $metaPath --dynamic-risk-file $riskPath --checkpoint (Join-Path $results 'checkpoint.json') --report (Join-Path $results 'fill-estimate.json') --capital 10000 --risk 0.01 --daily-dd 0.03 --max-dd 0.10 --slippage 0.02 --commission-per-lot 0
 if($LASTEXITCODE -ne 0){throw 'P1 fill simulator failed validation'}
 $fill=Get-Content (Join-Path $results 'fill-estimate.json') -Raw | ConvertFrom-Json
 if($fill.status -ne 'RESEARCH_ESTIMATED_FILLS_NOT_MT5_EXECUTION_PARITY'){throw 'Incorrect P1 fill output status'}
 Write-Host "P2_FILL_ESTIMATE ticks=$($fill.quote_count) closed=$($fill.closed_trades) net=$($fill.net_realized)"
 if($parity.parity.missing -gt 0 -or $parity.parity.extra -gt 0){
   throw "P2 ASOF SIGNAL PARITY NOT ESTABLISHED: missing=$($parity.parity.missing) extra=$($parity.parity.extra)"
 }
 $newsCsv=Join-Path $source 'calendar/mt5_usd_high_2025_03.csv'
 $coverage=Join-Path $source 'calendar/mt5_usd_high_2025_03_proof.json'
 & python (Join-Path $source 'news_guard.py') --csv $newsCsv --coverage $coverage --require-exhaustive --report (Join-Path $results 'news-core-audit.json')
 if($LASTEXITCODE -ne 0){throw 'Required historical core USD news archive failed integrity'}
 foreach($commission in @(0.0,3.5)){
   $feeLabel=if($commission -eq 0){'0'}else{'3_5'}
   $outPath=Join-Path $results ('fills-asof-core-fee-'+$feeLabel+'.json')
   $check=Join-Path $results ('checkpoint-asof-core-fee-'+$feeLabel+'.json')
   & python (Join-Path $source 'simulate_p1_fills.py') --ticks $ticksPath --events (Join-Path $results 'replayed-full.csv') --metadata $metaPath --dynamic-risk-file $riskPath --checkpoint $check --report $outPath --capital 10000 --risk 0.01 --daily-dd 0.03 --max-dd 0.10 --slippage 0.02 --commission-per-lot $commission --news-csv $newsCsv --news-coverage $coverage --require-news --require-exhaustive-news --require-broker-rules
   if($LASTEXITCODE -ne 0){throw "P2 broker/news execution gate failed, scenario $feeLabel"}
   $estimate=Get-Content $outPath -Raw|ConvertFrom-Json
   Write-Host "P2_CORE_NEWS fee_side=$commission filled=$($estimate.filled) closed=$($estimate.closed_trades) net=$($estimate.net_realized) reasons=$($estimate.reasons|ConvertTo-Json -Compress)"
 }
 $evidence=[ordered]@{
  status='MT5_RESEARCH_SMOKE_FINISHED'
  symbol='XAUUSD_EXNESS'; timeframe='M15'; model_requested=4
  window='2025-03-01 to 2025-03-31'; tester_report_present=$true
  event_rows=@($events).Count; read_only_no_orders=$true
  executed_by='V57_P2_AsOfCapture'; source='Exness imported native custom ticks'
  profit_factor_computed=$false; model_is_experimental=$true; m5_gap_replay_complete=$false
 }
 $evidence|ConvertTo-Json|Set-Content (Join-Path $results 'smoke-status.json') -Encoding utf8
 Write-Host ("V57_EXNESS event_rows="+@($events).Count+" report_present=true")
} finally {
 if($testProcess -and -not $testProcess.HasExited){Stop-Process -Id $testProcess.Id -Force -ErrorAction SilentlyContinue}
 Remove-Item $ini,$report -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
