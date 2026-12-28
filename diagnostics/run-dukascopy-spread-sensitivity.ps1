param([Parameter(Mandatory=$true)][ValidateSet(2023,2024,2025,2026)][int]$Year)
$ErrorActionPreference='Stop'
$homePath=$env:MT5_HOME
if($env:GITHUB_ACTIONS -ne 'true' -or !(Test-Path (Join-Path $homePath 'terminal64.exe')) -or
   $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'Windows demo terminal required'}
$work=Join-Path $env:RUNNER_TEMP "dukascopy-spread-$Year"
$dest=Join-Path $homePath 'MQL5/Experts/XAUUSD_Scalper_SpreadStudy.mq5'
$exe=[IO.Path]::ChangeExtension($dest,'.ex5')
$compileLog=Join-Path $work 'compile.log'
$setTemplate=Get-Content (Join-Path $env:GITHUB_WORKSPACE 'configs/technical.set') -Raw
$baseSet=(Join-Path $homePath 'MQL5/Profiles/Tester')
$out=Join-Path $env:GITHUB_WORKSPACE 'output'
$signalFile=Join-Path $out "spread-signals-$Year.csv"
$summaryFile=Join-Path $out "spread-scenarios-$Year.json"
New-Item -ItemType Directory -Force $work,$out,$baseSet,(Split-Path $dest -Parent)|Out-Null
if(!(Test-Path (Join-Path $out "year-$Year-cache.json"))){throw "Annual restored Dukascopy cache not verified"}
if($setTemplate -match '(?m)^MaxSpreadPrice=' -or
   $setTemplate -notmatch '(?m)^RiskPercent=1\.0\s*$' -or
   $setTemplate -notmatch '(?m)^RewardRisk=2\.0\s*$' -or
   $setTemplate -notmatch '(?m)^DailyDDPercent=3\.0\s*$' -or
   $setTemplate -notmatch '(?m)^MaxDDPercent=10\.0\s*$' -or
   $setTemplate -notmatch '(?m)^AllowTesterWithoutNews=true\s*$'){
  throw 'Baseline trading parameters no longer match audited values'
}
Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'src/XAUUSD_Scalper_SpreadStudy.mq5') $dest -Force
Remove-Item $exe -Force -ErrorAction SilentlyContinue
$compiler=Start-Process -FilePath (Join-Path $homePath 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$compileLog+'"') -PassThru
if(!$compiler.WaitForExit(150000)){throw 'Spread research EA compilation timeout'}
if(!(Test-Path $exe) -or !(Test-Path $compileLog) -or (Get-Content $compileLog -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Spread research EA compilation failed'}
Write-Host "DUKA_SPREAD_DIAG_COMPILE_OK year=$Year"
$scenarios=@()
$first=$true
foreach($limit in @(0.30,0.40,0.50,0.70)){
 $threshold=$limit.ToString('0.00',[Globalization.CultureInfo]::InvariantCulture)
 $runKey=$threshold.Replace('.','_')
 $name="spread-$Year-$runKey"
 $settingsPath=Join-Path $baseSet "$name.set"
 $setContent=$setTemplate.TrimEnd() + "`r`nMaxSpreadPrice=$threshold`r`n"
 # Only MaxSpreadPrice is appended to unchanged baseline settings.
 Set-Content -LiteralPath $settingsPath -Value $setContent -Encoding ascii
 $reportName="$name.htm"
 $report=Join-Path $homePath $reportName
 $ini=Join-Path $work "$name.ini"
 $through=if($Year -eq 2026){'2026.12.28'}else{"$Year.12.31"}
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
Expert=XAUUSD_Scalper_SpreadStudy.ex5
ExpertParameters=$name.set
Symbol=XAUUSD_DUKASCOPY_M1
Period=M5
Model=1
Optimization=0
FromDate=$Year.01.01
ToDate=$through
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
 Set-Content -LiteralPath $ini -Value $config -Encoding Unicode
 Remove-Item $report -Force -ErrorAction SilentlyContinue
 $p=Start-Process -FilePath (Join-Path $homePath 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{if(!$p.WaitForExit(1200000)){throw "Scenario tester timeout $Year $threshold"}}
 finally{if(!$p.HasExited){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue}}
 if(!(Test-Path $report) -or (Get-Item $report).Length -lt 1000){throw "Missing MT5 report $Year limit=$threshold"}
 $metricFile=Join-Path $work "$name-metrics.json"
 & ./scripts/parse-tester-report.ps1 -ReportPath $report -Stage 'spread-sensitivity-only' -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $metricFile
 $m=(Get-Content $metricFile -Raw|ConvertFrom-Json).metrics
 [long]$barCount=0;[long]$tickCount=0;[long]$trades=0
 [long]::TryParse(([string]$m.bars -replace '[, ]',''),[ref]$barCount)|Out-Null
 [long]::TryParse(([string]$m.ticks -replace '[, ]',''),[ref]$tickCount)|Out-Null
 [long]::TryParse(([string]$m.total_trades -replace '[, ]',''),[ref]$trades)|Out-Null
 if($barCount -lt 1000 -or $tickCount -lt 1000){throw "Invalid tester bars/ticks year=$Year limit=$threshold"}
 # Collect only allowlisted sampling and parameter-provenance markers.
 # Never export raw agent journals, account numbers or broker credentials.
 $logs=@()
 foreach($root in @((Join-Path $homePath 'Tester'),(Join-Path $homePath 'MQL5/Logs'),(Join-Path $homePath 'logs'))){
  if(Test-Path $root){
   $logs+=@(Get-ChildItem $root -File -Recurse -Filter '*.log' -ErrorAction SilentlyContinue |
      Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 35)
  }
 }
 $parameterSeen=$false
 $cleanStartSeen=$false
 $dirtyStartSeen=$false
 $events=@{}
 foreach($file in $logs){
  foreach($line in @(Get-Content $file.FullName -Tail 20000 -ErrorAction SilentlyContinue)){
   if($line -match 'XS1_SPREAD_SETTING_V1;max_spread=([0-9]+\.[0-9]{2})' -and $Matches[1] -eq $threshold){$parameterSeen=$true}
   if($line -match 'XS1_SPREAD_LOCK_START_V1;max_spread=([0-9]+\.[0-9]{2});daily=([01]);total=([01])' -and $Matches[1] -eq $threshold){
    if($Matches[2] -eq '0' -and $Matches[3] -eq '0'){$cleanStartSeen=$true}else{$dirtyStartSeen=$true}
   }
   if($first -and $line -match 'XS1_SPREAD_SAMPLE_V2;ts=(20\d{2}\.\d{2}\.\d{2} \d{2}:\d{2});side=(BUY|SELL);spread=([0-9]+(?:\.[0-9]+)?);ok030=([01]);ok040=([01]);ok050=([01]);ok070=([01])'){
    $ts=$Matches[1];$side=$Matches[2];$spread=$Matches[3]
    $p30=$Matches[4];$p40=$Matches[5];$p50=$Matches[6];$p70=$Matches[7]
    if($ts.StartsWith("$Year.")){$events["$ts|$side"]=[ordered]@{
      timestamp_utc=$ts;side=$side;mt5_simulated_spread=$spread
      pass_030=$p30;pass_040=$p40;pass_050=$p50;pass_070=$p70
    }}
   }
  }
 }
 if(!$parameterSeen){throw "MT5 did not confirm input MaxSpreadPrice=$threshold"}
 if(!$cleanStartSeen -or $dirtyStartSeen){throw "Spread scenario risk lock leaked between tester runs year=$Year limit=$threshold"}
 if($first){
  $expected=@{2023=2057;2024=1990;2025=2016;2026=1947}[$Year]
  if($events.Count -ne $expected){throw "Sanitized baseline signal events $($events.Count) differ from verified prior raw signals $expected"}
  $eventRows=@($events.Values|Sort-Object timestamp_utc,side)
  $eventRows|Export-Csv -Path $signalFile -NoTypeInformation -Encoding UTF8
  Write-Host "DUKA_SPREAD_SIM_QUOTE_EVENTS year=$Year count=$($events.Count)"
 }
 $row=[ordered]@{
  year=$Year;max_spread_usd=[double]$limit;simulation='MT5 M1 OHLC from Dukascopy custom M1 bars'
  account_currency='USD';deposit=1000;risk_percent=1;rr=2
  processed_bars=$barCount;processed_simulated_ticks=$tickCount
  total_trades=$trades;net_profit_usd=([string]$m.total_net_profit)
  gross_profit_usd=([string]$m.gross_profit)
  gross_loss_usd=([string]$m.gross_loss)
  profit_factor=([string]$m.profit_factor)
  equity_drawdown_maximal=([string]$m.equity_drawdown_maximal)
  history_quality=([string]$m.history_quality)
  tester_parameter_marker_verified=$true
 }
 $scenarios+=$row
 Write-Host "DUKA_SPREAD_SCENARIO year=$Year limit=$threshold bars=$barCount trades=$trades net=$($m.total_net_profit) pf=$($m.profit_factor)"
 $first=$false
 Remove-Item $report,$ini,$settingsPath,$metricFile -Force -ErrorAction SilentlyContinue
}
$priorTrades=@{2023=24;2024=27;2025=8;2026=8}[$Year]
if([long]$scenarios[0].total_trades -ne $priorTrades){
 throw "Control $Year 0.30 threshold trade count differs from prior verified baseline ($priorTrades)"
}
$scenarios|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $summaryFile -Encoding UTF8
Write-Host "DUKA_SPREAD_ALL_SCENARIOS_DONE year=$Year n=4 baseline_trades=$priorTrades"
