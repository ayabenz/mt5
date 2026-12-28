param([Parameter(Mandatory=$true)][ValidateSet(2023,2024,2025,2026)][int]$Year)
$ErrorActionPreference='Stop'
$terminalHome=$env:MT5_HOME
if($env:GITHUB_ACTIONS -ne 'true' -or !(Test-Path (Join-Path $terminalHome 'terminal64.exe')) -or
   $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'Isolated demo MT5 required'}
$source=Join-Path $env:GITHUB_WORKSPACE 'src/XAUUSD_Scalper_Analysis.mq5'
$dest=Join-Path $terminalHome 'MQL5/Experts/XAUUSD_Scalper_Analysis.mq5'
$compileLog=Join-Path $env:RUNNER_TEMP "xs1-analysis-$Year-compile.log"
$ex5=[IO.Path]::ChangeExtension($dest,'.ex5')
$set=Join-Path $terminalHome 'MQL5/Profiles/Tester/dukascopy-baseline.set'
$reportName="xs1-analysis-$Year.htm"
$report=Join-Path $terminalHome $reportName
$ini=Join-Path $env:RUNNER_TEMP "xs1-analysis-$Year.ini"
$outDir=Join-Path $env:GITHUB_WORKSPACE 'output'
$metricPath=Join-Path $outDir "signal-analysis-$Year-metrics.json"
$resultPath=Join-Path $outDir "signal-analysis-$Year.json"
$dealPath=Join-Path $outDir "signal-analysis-$Year-deals.json"
New-Item -ItemType Directory -Force $outDir,(Split-Path $dest -Parent),(Split-Path $set -Parent)|Out-Null
if(!(Test-Path (Join-Path $env:GITHUB_WORKSPACE "output/year-$Year-cache.json"))){throw 'Annual native source not verified'}
$setRaw=Get-Content (Join-Path $env:GITHUB_WORKSPACE 'configs/technical.set') -Raw
foreach($pattern in @('(?m)^RiskPercent=1\.0\s*$','(?m)^RewardRisk=2\.0\s*$','(?m)^DailyDDPercent=3\.0\s*$','(?m)^MaxDDPercent=10\.0\s*$','(?m)^AllowTesterWithoutNews=true\s*$')){
 if($setRaw -notmatch $pattern){throw 'Baseline risk inputs differ from audited USD backtest'}
}
Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs/technical.set') $set -Force
Copy-Item $source $dest -Force
Remove-Item $ex5 -Force -ErrorAction SilentlyContinue
$compiler=Start-Process -FilePath (Join-Path $terminalHome 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$compileLog+'"') -PassThru
if(!$compiler.WaitForExit(150000)){throw 'Analysis EA compiler timeout'}
if(!(Test-Path $ex5) -or !(Test-Path $compileLog) -or (Get-Content $compileLog -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Instrumented EA compiler verification failed'}
Write-Host "XS1_ANALYSIS_COMPILE_OK year=$Year"
$dateTo=if($Year -eq 2026){'2026.12.28'}else{"$Year.12.31"}
$settings=@"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=HFMarketsGlobal-Demo4
KeepPrivate=0
[Charts]
MaxBars=2000000
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
[Tester]
Expert=XAUUSD_Scalper_Analysis.ex5
ExpertParameters=dukascopy-baseline.set
Symbol=XAUUSD_DUKASCOPY_M1
Period=M5
Model=1
Optimization=0
FromDate=$Year.01.01
ToDate=$dateTo
Deposit=1000
Currency=USD
Leverage=1000
Report=$reportName
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
Set-Content $ini -Value $settings -Encoding Unicode
Remove-Item $report,$metricPath,$resultPath,$dealPath -Force -ErrorAction SilentlyContinue
try{
 $tester=Start-Process -FilePath (Join-Path $terminalHome 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{if(!$tester.WaitForExit(1200000)){throw 'Signal analysis tester timeout'}}
 finally{if(!$tester.HasExited){Stop-Process -Id $tester.Id -Force -ErrorAction SilentlyContinue}}
 if(!(Test-Path $report) -or (Get-Item $report).Length -lt 1000){throw 'No analysis tester report'}
 & ./scripts/parse-tester-report.ps1 -ReportPath $report -Stage 'signal-analysis-m1-ohlc' -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $metricPath
 $metrics=Get-Content $metricPath -Raw|ConvertFrom-Json
 $bars=0L; $ticks=0L; $trades=0L
 [long]::TryParse(([string]$metrics.metrics.bars -replace '[, ]',''),[ref]$bars)|Out-Null
 [long]::TryParse(([string]$metrics.metrics.ticks -replace '[, ]',''),[ref]$ticks)|Out-Null
 [long]::TryParse(([string]$metrics.metrics.total_trades -replace '[, ]',''),[ref]$trades)|Out-Null
 if($bars -lt 1000 -or $ticks -lt 1000){throw 'Analysis tester no valid bars/ticks'}
 & python scripts/parse-dukascopy-deals.py --report $report --output $dealPath --year $Year
 if($LASTEXITCODE -ne 0){throw 'Sanitized deal extraction failed'}
 # The terminal starts fresh for this run. Scan bounded journal lines only,
 # parse the two fully allowlisted counters, never export raw broker journals.
 $roots=@((Join-Path $terminalHome 'Tester'),(Join-Path $terminalHome 'MQL5/Logs'),(Join-Path $terminalHome 'logs'))
 $logs=@()
 foreach($root in $roots){
  if(Test-Path $root){
   $logs+=@(Get-ChildItem $root -Recurse -File -Filter '*.log' -ErrorAction SilentlyContinue |
             Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 24)
  }
 }
 $counterLines=@()
 foreach($file in $logs){
  foreach($line in @(Get-Content $file.FullName -Tail 6000 -ErrorAction SilentlyContinue)){
   if($line.Contains('XS1_ANALYSIS_V1;') -or $line.Contains('XS1_ANALYSIS_EXITS_V1;') -or $line.Contains('XS1_DIAG_V1;')){
    $counterLines+=$line
   }
  }
 }
 function SafeCounters([string]$tag,[string[]]$keys){
  $lines=@($counterLines|Where-Object {$_.Contains($tag+';')})
  $rows=@()
  foreach($line in $lines){
   $start=$line.IndexOf($tag+';')
   $segment=$line.Substring($start)
   $values=[ordered]@{}
   foreach($field in ($segment -split ';'|Select-Object -Skip 1)){
    if($field -match '^([a-z_]+)=([0-9]+)$' -and $Matches[1] -in $keys){
     $values[$Matches[1]]=[long]$Matches[2]
    }
   }
   if($values.Count -gt 0){$rows+=$values}
  }
  return $rows
 }
 $analysisKeys=@('bar','indicators_unavailable','ready','bull_trend','bear_trend',
 'buy_pullback','sell_pullback','buy_candle','sell_candle','buy_rsi','sell_rsi',
 'raw_buy','raw_sell','buy_session_pass','sell_session_pass','buy_spread_pass',
 'sell_spread_pass','buy_position_pass','sell_position_pass','buy_news_pass',
 'sell_news_pass','buy_risk_pass','sell_risk_pass','exit_sl','exit_tp',
 'exit_other','exit_profit','exit_loss','exit_flat')
 $diagKeys=@('bars','invalid_quote','risk_lock','session','spread','position',
 'news','no_signal','buy_signal','sell_signal','bad_prices','lot',
 'order_failed','order_accepted','lot_volume_spec','lot_calc_profit',
 'lot_min_risk','lot_margin')
 $readings=@(SafeCounters 'XS1_ANALYSIS_V1' $analysisKeys)
 $exitReadings=@(SafeCounters 'XS1_ANALYSIS_EXITS_V1' $analysisKeys)
 $oldReadings=@(SafeCounters 'XS1_DIAG_V1' $diagKeys)
 if($readings.Count -lt 1 -or $exitReadings.Count -lt 1 -or $oldReadings.Count -lt 1){throw 'No end-of-test stage, exit or baseline counters in MT5 journals'}
 # OnDeinit can be emitted more than once by separate tester agents. Select
 # the complete row with the greatest processed bars; never sum duplicates.
 $readings=@($readings|Sort-Object {[long]$_.bar} -Descending)
 $oldReadings=@($oldReadings|Sort-Object {[long]$_.bars} -Descending)
 $raw=$readings[0]
 $exits=$exitReadings[0]
 foreach($key in @('exit_sl','exit_tp','exit_other','exit_profit','exit_loss','exit_flat')){
  if(!$exits.Contains($key)){throw "Analysis exit counter missing $key"}
  $raw[$key]=$exits[$key]
 }
 $diag=$oldReadings[0]
 if($raw.Count -ne $analysisKeys.Count -or $diag.Count -ne $diagKeys.Count){throw "Signal counters incomplete: analysis=$($raw.Count) diag=$($diag.Count)"}
 if([long]$raw.bar -ne [long]$diag.bars -or [long]$raw.raw_buy -ne [long]$raw.buy_rsi -or
    [long]$raw.raw_sell -ne [long]$raw.sell_rsi){throw 'Analysis counter invariants failed'}
 if([long]$diag.order_accepted -gt [long]($raw.raw_buy+$raw.raw_sell)){throw 'More orders than raw signals'}
 $record=[ordered]@{
  year=$Year;strategy='XAUUSD_Scalper_V1_readonly_analysis_copy'
  symbol='XAUUSD_DUKASCOPY_M1';model='M1_OHLC_synthetic_ticks'
  currency='USD';deposit=1000;rr=2.0;risk_percent=1.0
  source_quality_label=$metrics.metrics.history_quality
  tester_bars=$bars;tester_ticks=$ticks;tester_total_trades=$trades
  raw_signal_stage=$raw
  first_blocker_and_orders=$diag
  exit_reason_accounting='MT5 DEAL_REASON on exit transactions, not identical to original stop or BE/trailing'
  news_filter='historically_unverified_allowtesterwithoutnews'
  trade_performance_grade='diagnostic_only'
 }
 $record|ConvertTo-Json -Depth 8|Set-Content $resultPath -Encoding UTF8
 Write-Host "XS1_THREE_LEVEL_RESULT year=$Year raw_buy=$($raw.raw_buy) raw_sell=$($raw.raw_sell) accepted=$($diag.order_accepted) risk_lock=$($diag.risk_lock) no_signal=$($diag.no_signal) session=$($diag.session) spread=$($diag.spread) lot=$($diag.lot) exit_sl=$($raw.exit_sl) exit_tp=$($raw.exit_tp) exit_other=$($raw.exit_other)"
}finally{
 Remove-Item $report,$ini -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
