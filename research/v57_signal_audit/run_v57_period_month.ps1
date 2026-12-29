param([Parameter(Mandatory=$true)][ValidatePattern('^202(5(0[1-9]|1[0-2])|601)$')][string]$Month)
$ErrorActionPreference='Stop'
$root=$env:GITHUB_WORKSPACE
$mt5=$env:MT5_HOME
if(-not $mt5 -or -not (Test-Path (Join-Path $mt5 'terminal64.exe'))){throw 'Missing MT5 terminal'}
$editor=Join-Path $mt5 'metaeditor64.exe'
$terminal=Join-Path $mt5 'terminal64.exe'
$source=Join-Path $root 'research/v57_signal_audit'
$results=Join-Path $root ('output/v57-all-periods/'+$Month)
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
$ini=Join-Path $env:RUNNER_TEMP ('v57-all-periods-'+$Month+'.ini')
$report=Join-Path $mt5 ('v57-all-periods-'+$Month+'.htm')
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
FromDate=$($Month.Substring(0,4)).$($Month.Substring(4,2)).01
ToDate=$($Month.Substring(0,4)).$($Month.Substring(4,2)).$([DateTime]::DaysInMonth([int]$Month.Substring(0,4),[int]$Month.Substring(4,2)))
Deposit=10000
Currency=USD
Leverage=1000
Report=v57-all-periods-$Month.htm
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
 $monthStart=[datetime]::ParseExact(($Month+'01'),'yyyyMMdd',$null,[Globalization.DateTimeStyles]::AssumeUniversal)
 $monthEnd=$monthStart.AddMonths(1)
 $beginMillis=([DateTimeOffset]::new($monthStart)).ToUnixTimeMilliseconds()
 $endMillis=([DateTimeOffset]::new($monthEnd)).ToUnixTimeMilliseconds()
 $badMonth=@($events | Where-Object { [long]$_.tick_time_msc -lt $beginMillis -or [long]$_.tick_time_msc -ge $endMillis })
 if($badMonth.Count -gt 0){throw "Events found outside selected month: $Month, rows=$($badMonth.Count)"}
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
 # Independent validation parity only; no trade simulations without May verified news calendar.
 if($parity.parity.missing -ne 0 -or $parity.parity.extra -ne 0){
  throw "VALIDATION SIGNAL PARITY FAILED: missing=$($parity.parity.missing) extra=$($parity.parity.extra)"
 }
 Write-Host "V57_PERIOD_${Month}_SIGNAL_PARITY=$($parity.parity.matched) excess=$($parity.parity.extra)"
 $outcomesScript=Join-Path $source 'analyze_signal_first_passage.py'
 & python $outcomesScript --ticks $ticksPath --events (Join-Path $results 'events.csv') --replay-levels (Join-Path $results 'replayed-parity.csv') --tick-size 0.01 --summary (Join-Path $results 'signal-outcomes.json') --signals (Join-Path $results 'signal-outcomes.csv')
 if($LASTEXITCODE -ne 0){throw 'Signal SL/TP first passage evaluation failed'}
 $firstPass=Get-Content (Join-Path $results 'signal-outcomes.json') -Raw|ConvertFrom-Json
 if($firstPass.status -ne 'V57_SIGNAL_FIRST_PASSAGE_NOT_FILLED_TRADES' -or $firstPass.setups -le 0){
   throw 'Signal outcome audit did not generate valid research output'
 }
 Write-Host "V57_SIGNAL_OUTCOME window=$Month setups=$($firstPass.setups) tp1=$($firstPass.tp1_touched) tp2=$($firstPass.tp2_touched) sl=$($firstPass.sl_touched)"
 $cmp=Join-Path $source 'compare_v57_entry_modes.py'
 & python $cmp --ticks $ticksPath --events (Join-Path $results 'events.csv') --replay-levels (Join-Path $results 'replayed-parity.csv') --tick-size 0.01 --expiry-hours 24 --slippage 0.02 --commission 3.5 --profit-per-lot-price-unit 100 --summary (Join-Path $results 'entry-comparison.json') --detail (Join-Path $results 'entry-comparison.csv')
 if($LASTEXITCODE -ne 0){throw 'Signal entry mode comparison failed'}
 $comparison=Get-Content (Join-Path $results 'entry-comparison.json') -Raw|ConvertFrom-Json
 if($comparison.signals -ne $firstPass.setups -or $comparison.status -ne 'OFFLINE_PAIRED_ENTRY_COMPARISON_NOT_BROKER_EXECUTION'){
  throw 'Signal count / entry model provenance mismatch'
 }
 Write-Host "V57_ENTRY_COMPARE_$Month market=$($comparison.market.entered) zone=$($comparison.zone.entered) market_R=$($comparison.market.mean_r_closed) zone_R=$($comparison.zone.mean_r_closed)"
 $evidence=[ordered]@{
  status='MT5_RESEARCH_SMOKE_FINISHED'
  symbol='XAUUSD_EXNESS'; timeframe='M15'; model_requested=4
  window=$Month; period_group=$(if($Month -le '202504'){'TRAINING'}else{'VALIDATION'}); tester_report_present=$true
  event_rows=@($events).Count; read_only_no_orders=$true
  executed_by='V57_P2_AsOfCapture'; source='Exness imported native custom ticks'
  profit_factor_computed=$false; model_is_experimental=$true; m5_gap_replay_complete=$false
  validation_only=$true; signal_level_outcome_only=$true; backtest_with_news=$false; broker_execution_model_applied=$false
 }
 $evidence|ConvertTo-Json|Set-Content (Join-Path $results 'smoke-status.json') -Encoding utf8
 Write-Host ("V57_EXNESS event_rows="+@($events).Count+" report_present=true")
} finally {
 if($testProcess -and -not $testProcess.HasExited){Stop-Process -Id $testProcess.Id -Force -ErrorAction SilentlyContinue}
 Remove-Item $ini,$report -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
 -and ([long]$_.tick_time_msc -lt ([DateTimeOffset]$monthStart).ToUnixTimeMilliseconds() -or [long]$_.tick_time_msc -ge ([DateTimeOffset]$monthEnd).ToUnixTimeMilliseconds()) })
 if($badMonth.Count){throw "Events out of requested month $Month: $($badMonth.Count)"}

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
 # Independent validation parity only; no trade simulations without May verified news calendar.
 if($parity.parity.missing -ne 0 -or $parity.parity.extra -ne 0){
  throw "VALIDATION SIGNAL PARITY FAILED: missing=$($parity.parity.missing) extra=$($parity.parity.extra)"
 }
 Write-Host "V57_PERIOD_${Month}_SIGNAL_PARITY=$($parity.parity.matched) excess=$($parity.parity.extra)"
 $outcomesScript=Join-Path $source 'analyze_signal_first_passage.py'
 & python $outcomesScript --ticks $ticksPath --events (Join-Path $results 'events.csv') --replay-levels (Join-Path $results 'replayed-parity.csv') --tick-size 0.01 --summary (Join-Path $results 'signal-outcomes.json') --signals (Join-Path $results 'signal-outcomes.csv')
 if($LASTEXITCODE -ne 0){throw 'Signal SL/TP first passage evaluation failed'}
 $firstPass=Get-Content (Join-Path $results 'signal-outcomes.json') -Raw|ConvertFrom-Json
 if($firstPass.status -ne 'V57_SIGNAL_FIRST_PASSAGE_NOT_FILLED_TRADES' -or $firstPass.setups -le 0){
   throw 'Signal outcome audit did not generate valid research output'
 }
 Write-Host "V57_SIGNAL_OUTCOME window=$Month setups=$($firstPass.setups) tp1=$($firstPass.tp1_touched) tp2=$($firstPass.tp2_touched) sl=$($firstPass.sl_touched)"
 $cmp=Join-Path $source 'compare_v57_entry_modes.py'
 & python $cmp --ticks $ticksPath --events (Join-Path $results 'events.csv') --replay-levels (Join-Path $results 'replayed-parity.csv') --tick-size 0.01 --expiry-hours 24 --slippage 0.02 --commission 3.5 --profit-per-lot-price-unit 100 --summary (Join-Path $results 'entry-comparison.json') --detail (Join-Path $results 'entry-comparison.csv')
 if($LASTEXITCODE -ne 0){throw 'Signal entry mode comparison failed'}
 $comparison=Get-Content (Join-Path $results 'entry-comparison.json') -Raw|ConvertFrom-Json
 if($comparison.signals -ne $firstPass.setups -or $comparison.status -ne 'OFFLINE_PAIRED_ENTRY_COMPARISON_NOT_BROKER_EXECUTION'){
  throw 'Signal count / entry model provenance mismatch'
 }
 Write-Host "V57_ENTRY_COMPARE_$Month market=$($comparison.market.entered) zone=$($comparison.zone.entered) market_R=$($comparison.market.mean_r_closed) zone_R=$($comparison.zone.mean_r_closed)"
 $evidence=[ordered]@{
  status='MT5_RESEARCH_SMOKE_FINISHED'
  symbol='XAUUSD_EXNESS'; timeframe='M15'; model_requested=4
  window=$Month; period_group=$(if($Month -le '202504'){'TRAINING'}else{'VALIDATION'}); tester_report_present=$true
  event_rows=@($events).Count; read_only_no_orders=$true
  executed_by='V57_P2_AsOfCapture'; source='Exness imported native custom ticks'
  profit_factor_computed=$false; model_is_experimental=$true; m5_gap_replay_complete=$false
  validation_only=$true; signal_level_outcome_only=$true; backtest_with_news=$false; broker_execution_model_applied=$false
 }
 $evidence|ConvertTo-Json|Set-Content (Join-Path $results 'smoke-status.json') -Encoding utf8
 Write-Host ("V57_EXNESS event_rows="+@($events).Count+" report_present=true")
} finally {
 if($testProcess -and -not $testProcess.HasExited){Stop-Process -Id $testProcess.Id -Force -ErrorAction SilentlyContinue}
 Remove-Item $ini,$report -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
