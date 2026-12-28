param()
$ErrorActionPreference='Stop'
$terminalHome=$env:MT5_HOME
if($env:GITHUB_ACTIONS -ne 'true' -or !$terminalHome -or
   $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){
 throw 'Original EA parity tester requires isolated Windows MT5 demo'
}
$root=$env:GITHUB_WORKSPACE
$out=Join-Path $root 'output'
$proofPath=Join-Path $out 'p1-month-tick-import.json'
$controlPath=Join-Path $out 'p1-month-tick-tester.json'
if(!(Test-Path $proofPath) -or !(Test-Path $controlPath)){throw 'No successful P1 full month provenance evidence'}
$proof=Get-Content $proofPath -Raw|ConvertFrom-Json
$control=Get-Content $controlPath -Raw|ConvertFrom-Json
if($proof.status -ne 'verified_native_custom_symbol_tick_readback' -or
   $proof.original_tick_count -ne 2733576 -or
   $proof.native_copyticksrange_count -ne $proof.original_tick_count -or
   $control.tester_real_tick_model_requested_and_report_nonzero -ne $true){
 throw 'March 2024 real-tick source/tester proof mismatch'
}
$original=Join-Path $root 'src/XAUUSD_Scalper_V1.mq5'
$dest=Join-Path $terminalHome 'MQL5/Experts/XAUUSD_Scalper_V1.mq5'
$set=Join-Path $terminalHome 'MQL5/Profiles/Tester/dukascopy-parity-fixed.set'
$compileLog=Join-Path $env:RUNNER_TEMP 'xs1-march-parity-compile.log'
$ex5=[IO.Path]::ChangeExtension($dest,'.ex5')
New-Item -ItemType Directory -Force $out,(Split-Path $dest -Parent),(Split-Path $set -Parent)|Out-Null
# Preserve the exact already-published fixed parameters. No experimental overrides.
$setBody=Get-Content (Join-Path $root 'configs/technical.set') -Raw
foreach($requirement in @('(?m)^RiskPercent=1\.0\s*$','(?m)^RewardRisk=2\.0\s*$',
    '(?m)^DailyDDPercent=3\.0\s*$','(?m)^MaxDDPercent=10\.0\s*$',
    '(?m)^AllowTesterWithoutNews=true\s*$')){
 if($setBody -notmatch $requirement){throw 'Baseline trading settings changed'}
}
if($setBody -match '(?m)^MaxSpreadPrice=' -or
   (Get-Content $original -Raw) -notmatch 'input double MaxSpreadPrice=0\.30;'){
 throw 'Baseline 0.30 spread source default changed'
}
Copy-Item $original $dest -Force
Copy-Item (Join-Path $root 'configs/technical.set') $set -Force
Remove-Item $ex5,$compileLog -Force -ErrorAction SilentlyContinue
$comp=Start-Process -FilePath (Join-Path $terminalHome 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$compileLog+'"') -PassThru
if(!$comp.WaitForExit(150000)){throw 'Original EA compiler timed out'}
if(!(Test-Path $ex5) -or !(Test-Path $compileLog) -or
   (Get-Content $compileLog -Raw) -notmatch '(?i)\b0 errors?\b'){
 throw 'Original unchanged EA failed compiler verification'
}
$sha=(Get-FileHash $original -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Host "XS1_MARCH_PARITY_ORIGINAL_COMPILED sha256=$sha"
$observations=@()
foreach($model in @(4,1)){
 $reportName="xs1-march-2024-unchanged-model-$model.htm"
 $report=Join-Path $terminalHome $reportName
 $ini=Join-Path $env:RUNNER_TEMP "xs1-march-parity-$model.ini"
 $stage=if($model -eq 4){'xs1-march-observed-real-ticks'}else{'xs1-march-synthetic-m1-ohlc'}
 $config=@"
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
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=dukascopy-parity-fixed.set
Symbol=XAUUSD_DUKASCOPY_M1
Period=M5
Model=$model
Optimization=0
FromDate=2024.03.01
ToDate=2024.04.01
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
 Set-Content $ini -Value $config -Encoding Unicode
 Remove-Item $report -Force -ErrorAction SilentlyContinue
 $process=Start-Process -FilePath (Join-Path $terminalHome 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{if(!$process.WaitForExit(420000)){throw "EA tester model $model timeout"}}
 finally{if(!$process.HasExited){Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue}}
 if(!(Test-Path $report) -or (Get-Item $report).Length -lt 1000){
  throw "EA tester model $model produced no report"
 }
 $metricsPath=Join-Path $out "xs1-march-parity-model-$model-metrics.json"
 $dealsPath=Join-Path $out "xs1-march-parity-model-$model-deals.json"
 & ./scripts/parse-tester-report.ps1 -ReportPath $report -Stage $stage -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $metricsPath
 & python ./scripts/parse-dukascopy-deals.py --report $report --output $dealsPath --year 2024
 if($LASTEXITCODE -ne 0){throw 'Safe deal extraction failed'}
 $metrics=(Get-Content $metricsPath -Raw|ConvertFrom-Json).metrics
 $deals=Get-Content $dealsPath -Raw|ConvertFrom-Json
 [long]$bars=0;[long]$ticks=0;[long]$trades=0
 [long]::TryParse(([string]$metrics.bars -replace '[, ]',''),[ref]$bars)|Out-Null
 [long]::TryParse(([string]$metrics.ticks -replace '[, ]',''),[ref]$ticks)|Out-Null
 [long]::TryParse(([string]$metrics.total_trades -replace '[, ]',''),[ref]$trades)|Out-Null
 if($bars -ne 5532){throw "EA run M5 processed bars differ from verified control month: model=$model bars=$bars"}
 if($model -eq 4 -and $ticks -ne [long]$proof.original_tick_count){throw 'EA real-tick tester did not use all imported observed source ticks'}
 if($model -eq 1 -and $ticks -ne 110441){throw 'OHLC EA model differs from validated synthetic control'}
 if($deals.deal_section_found -ne $true){throw 'No recognized MT5 trade/deal ledger section'}
 $observations+=([ordered]@{
  tester_model=$model;model_label=$stage;bars=$bars;ticks=$ticks;trades=$trades
  net_profit_usd=[string]$metrics.total_net_profit;profit_factor=[string]$metrics.profit_factor
  gross_profit_usd=[string]$metrics.gross_profit;gross_loss_usd=[string]$metrics.gross_loss
  equity_drawdown_maximal=[string]$metrics.equity_drawdown_maximal
  history_quality=[string]$metrics.history_quality;closed_deal_rows=$deals.closed_deal_rows
  recognized_ledger=$true
 })
 Write-Host "XS1_MARCH_PARITY model=$model bars=$bars ticks=$ticks trades=$trades net=$($metrics.total_net_profit) pf=$($metrics.profit_factor) dd=$($metrics.equity_drawdown_maximal)"
 Remove-Item $report,$ini -Force -ErrorAction SilentlyContinue
}
if($observations.Count -ne 2){throw 'Missing one tester model'}
[ordered]@{
 status='completed_both_models'
 training_month='2024-03';symbol='XAUUSD_DUKASCOPY_M1';timeframe='M5'
 original_ea_source_sha256=$sha;strategy_changed=$false
 deposit_usd=1000;risk_percent=1;reward_risk=2
 max_spread_price_usd_per_oz=0.30;daily_dd_percent=3;max_dd_percent=10
 historical_news_filter_verified=$false
 historical_cost_and_slippage_verified=$false
 observed_source_tick_count=[long]$proof.original_tick_count
 real_tick_source_readback_count=[long]$proof.native_copyticksrange_count
 observed_ticks_are_bid_ask_quotes_not_verified_broker_fills=$true
 models=$observations
 sample_is_training_not_untouched_holdout=$true
 profitability_validated=$false
}|ConvertTo-Json -Depth 6|Set-Content (Join-Path $out 'xs1-march-real-vs-ohlc.json') -Encoding utf8
