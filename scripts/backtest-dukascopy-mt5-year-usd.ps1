param([Parameter(Mandatory=$true)][ValidateRange(2021,2026)][int]$Year)
$ErrorActionPreference='Stop'
$homePath=$env:MT5_HOME
if($env:GITHUB_ACTIONS -ne 'true' -or !(Test-Path (Join-Path $homePath 'terminal64.exe')) -or
   $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'Demo-only tester prerequisites unavailable'}
$source=Join-Path $env:GITHUB_WORKSPACE 'configs/technical.set'
$rawSet=Get-Content $source -Raw
foreach($required in @('(?m)^RiskPercent=1\.0\s*$','(?m)^RewardRisk=2\.0\s*$','(?m)^DailyDDPercent=3\.0\s*$','(?m)^MaxDDPercent=10\.0\s*$','(?m)^AllowTesterWithoutNews=true\s*$')){
 if($rawSet -notmatch $required){throw 'Baseline technical parameter set changed'}
}
$set=Join-Path $homePath 'MQL5/Profiles/Tester/dukascopy-baseline.set'
New-Item -ItemType Directory -Force (Split-Path $set -Parent)|Out-Null
Copy-Item $source $set -Force
$ini=Join-Path $env:RUNNER_TEMP "dukascopy-$Year-tester.ini"
$reportName="duka-usd-$Year.htm"
$report=Join-Path $homePath $reportName
$metrics=Join-Path $env:GITHUB_WORKSPACE "output/year-$Year-metrics.json"
$trades=Join-Path $env:GITHUB_WORKSPACE "output/year-$Year-deals.json"
$status=Join-Path $env:GITHUB_WORKSPACE "output/year-$Year-status.json"
$ea=Join-Path $homePath 'MQL5/Experts/XAUUSD_Scalper_V1.ex5'
if(!(Test-Path $ea)){throw 'Same-runner compiled Expert Advisor missing'}
if(!(Test-Path (Join-Path $env:GITHUB_WORKSPACE "output/year-$Year-cache.json"))){throw 'Native Dukascopy year not verified'}
$from="$Year.01.01"
$to=if($Year -eq 2026){"2026.12.28"}else{"$Year.12.31"}
# 2026 history is incomplete and ends at source's latest observed candle; tester ends at the current date.
# M1 OHLC model (1), NOT Every Tick Based on Real Ticks.
$contents=@"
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
ExpertParameters=dukascopy-baseline.set
Symbol=XAUUSD_DUKASCOPY_M1
Period=M5
Model=1
Optimization=0
FromDate=$from
ToDate=$to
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
Set-Content -LiteralPath $ini -Value $contents -Encoding Unicode
Remove-Item $report,$metrics,$trades,$status -Force -ErrorAction SilentlyContinue
try{
 $p=Start-Process -FilePath (Join-Path $homePath 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{
  if(!$p.WaitForExit(1200000)){throw "Year $Year tester exceeded 20 minutes"}
 }finally{
  if(!$p.HasExited){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue}
 }
 if(!(Test-Path $report) -or (Get-Item $report).Length -lt 1000){throw 'MT5 tester produced no usable HTML report'}
 & ./scripts/parse-tester-report.ps1 -ReportPath $report -Stage 'dukascopy-m1-ohlc' -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $metrics
 $m=Get-Content $metrics -Raw|ConvertFrom-Json
 $bars=0L;$ticks=0L;$dealCount=0L;$tradeCount=0L
 foreach($entry in @(@('bars','bars'),@('ticks','ticks'),@('total_trades','tradeCount'),@('total_deals','dealCount'))){
  $value=0L
  [long]::TryParse(([string]$m.metrics.($entry[0]) -replace '[, ]',''),[ref]$value)|Out-Null
  Set-Variable -Name $entry[1] -Value $value
 }
 Write-Host "DUKA_YEAR_TESTER_DIAGNOSTICS year=$Year bars=$bars ticks=$ticks trades=$tradeCount deals=$dealCount parsed=$($m.parsed_metrics_count)"
 if($bars -lt 1000 -or $ticks -lt 1000){
  # Run a nontrading EA with identical settings to isolate custom-M1 history support.
  $controlSrc=Join-Path $env:GITHUB_WORKSPACE 'diagnostics/Dukascopy_Control_EA.mq5'
  $controlDst=Join-Path $homePath 'MQL5/Experts/Dukascopy_Control_EA.mq5'
  $controlLog=Join-Path $env:RUNNER_TEMP "duka-$Year-control-compile.log"
  Copy-Item $controlSrc $controlDst -Force
  $compile=Start-Process -FilePath (Join-Path $homePath 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$controlDst+'" /log:"'+$controlLog+'"') -PassThru
  if(!$compile.WaitForExit(120000)){throw 'Control EA compiler timeout'}
  if(!(Test-Path ([IO.Path]::ChangeExtension($controlDst,'.ex5'))) -or (Get-Content $controlLog -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Control EA compile not verified'}
  $controlReportName="duka-$Year-control.htm"
  $controlReport=Join-Path $homePath $controlReportName
  $controlIni=Join-Path $env:RUNNER_TEMP "duka-$Year-control.ini"
  $controlConfig=$contents.Replace('Expert=XAUUSD_Scalper_V1.ex5','Expert=Dukascopy_Control_EA.ex5').Replace("Report=$reportName","Report=$controlReportName")
  Set-Content $controlIni -Value $controlConfig -Encoding Unicode
  Remove-Item $controlReport -Force -ErrorAction SilentlyContinue
  $controlProcess=Start-Process -FilePath (Join-Path $homePath 'terminal64.exe') -ArgumentList ('/portable /config:"'+$controlIni+'"') -PassThru
  try{if(!$controlProcess.WaitForExit(240000)){throw 'Control tester timeout'}}
  finally{if(!$controlProcess.HasExited){Stop-Process -Id $controlProcess.Id -Force -ErrorAction SilentlyContinue}}
  if((Test-Path $controlReport) -and (Get-Item $controlReport).Length -ge 1000){
    $controlMetrics=Join-Path $env:GITHUB_WORKSPACE "output/year-$Year-control.json"
    & ./scripts/parse-tester-report.ps1 -ReportPath $controlReport -Stage 'dukascopy-control' -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $controlMetrics
    $control=Get-Content $controlMetrics -Raw|ConvertFrom-Json
    Write-Host "DUKA_YEAR_CONTROL_DIAGNOSTICS year=$Year bars=$($control.metrics.bars) ticks=$($control.metrics.ticks)"
  }
  Remove-Item $controlIni,$controlReport -Force -ErrorAction SilentlyContinue
  throw "Year $Year zero or insufficient tester bars/ticks; exclude performance results"
 }
 & python scripts/parse-dukascopy-deals.py --report $report --output $trades --year $Year
 if($LASTEXITCODE -ne 0){throw 'Transaction extraction failed'}
 $d=Get-Content $trades -Raw|ConvertFrom-Json
 # Never claim a complete raw-trade extract when the tester HTML layout is unrecognized.
 $dealExtraction=if($d.deal_section_found){'parsed'}else{'unavailable'}
 if([long]$tradeCount -gt 0 -and !$d.deal_section_found){Write-Host 'DUKA_YEAR_WARNING trades reported but sanitized deal table not recognizable'}
 [ordered]@{
  status='tester_report_with_nonzero_history'
  year=$Year;symbol='XAUUSD_DUKASCOPY_M1';timeframe='M5'
  from=$from;to=$to;account_currency='USD';deposit=1000;leverage=1000
  risk_percent=1.0;reward_risk=2.0;daily_dd_percent=3.0;maximum_dd_percent=10.0
  experiment_currency='USD';simulated_deposit_usd=1000;not_comparable_to_idr_baseline=true
  news_filter='NOT VALIDATED: explicit AllowTesterWithoutNews=true; historical news dataset absent'
  model='M1_OHLC_1_no_observed_real_ticks'
  processed_bars=$bars;processed_ticks=$ticks
  total_trades=$tradeCount;total_deals=$dealCount
  sanitized_deal_extraction=$dealExtraction;performance_validated=$false
  profitability_requires_independent_validation=$true
 }|ConvertTo-Json -Depth 5|Set-Content $status -Encoding UTF8
 Write-Host "DUKA_YEAR_TESTER_VALID year=$Year bars=$bars ticks=$ticks trades=$tradeCount deals=$dealCount deal_extract=$dealExtraction"
}finally{
 Remove-Item $ini,$report -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_PASSWORD,Env:\HFM_DEMO_LOGIN -ErrorAction SilentlyContinue
}
