param([Parameter(Mandatory=$true)][ValidateSet(2023,2024,2025,2026)][int]$Year)
$ErrorActionPreference='Stop'
$mt5Home=$env:MT5_HOME
if($env:GITHUB_ACTIONS -ne 'true' -or $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'Demo-only MT5 required'}
$src=Join-Path $env:GITHUB_WORKSPACE 'src/XAUUSD_Scalper_RiskLockAudit.mq5'
$dst=Join-Path $mt5Home 'MQL5/Experts/XAUUSD_Scalper_RiskLockAudit.mq5'
$log=Join-Path $env:RUNNER_TEMP "risk-audit-$Year-compile.log"
$set=Join-Path $mt5Home 'MQL5/Profiles/Tester/dukascopy-baseline.set'
$raw=Get-Content (Join-Path $env:GITHUB_WORKSPACE 'configs/technical.set') -Raw
foreach($req in @('(?m)^RiskPercent=1\.0\s*$','(?m)^DailyDDPercent=3\.0\s*$','(?m)^MaxDDPercent=10\.0\s*$','(?m)^AllowTesterWithoutNews=true\s*$')){
 if($raw -notmatch $req){throw 'Original fixed-risk set not preserved'}
}
New-Item -ItemType Directory -Force (Split-Path $dst -Parent),(Split-Path $set -Parent),(Join-Path $env:GITHUB_WORKSPACE 'output')|Out-Null
Copy-Item $src $dst -Force
Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs/technical.set') $set -Force
$ex5=[IO.Path]::ChangeExtension($dst,'.ex5')
Remove-Item $ex5 -Force -ErrorAction SilentlyContinue
$c=Start-Process -FilePath (Join-Path $mt5Home 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$log+'"') -PassThru
if(!$c.WaitForExit(150000)){throw 'Risk audit compiler timeout'}
if(!(Test-Path $ex5) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Risk audit EA not compiled'}
$reportName="xs1-risk-audit-$Year.htm"
$report=Join-Path $mt5Home $reportName
$config=Join-Path $env:RUNNER_TEMP "xs1-risk-audit-$Year.ini"
$end=if($Year -eq 2026){'2026.12.28'}else{"$Year.12.31"}
$ini=@"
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
Expert=XAUUSD_Scalper_RiskLockAudit.ex5
ExpertParameters=dukascopy-baseline.set
Symbol=XAUUSD_DUKASCOPY_M1
Period=M5
Model=1
Optimization=0
FromDate=$Year.01.01
ToDate=$end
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
Set-Content $config -Value $ini -Encoding Unicode
Remove-Item $report -Force -ErrorAction SilentlyContinue
$p=Start-Process -FilePath (Join-Path $mt5Home 'terminal64.exe') -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
try{if(!$p.WaitForExit(1200000)){throw 'Risk lock annual tester timeout'}}
finally{if(!$p.HasExited){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue}}
if(!(Test-Path $report) -or (Get-Item $report).Length -lt 1000){throw 'Annual tester report unavailable'}
$metric=Join-Path $env:RUNNER_TEMP "risk-$Year-metrics.json"
& ./scripts/parse-tester-report.ps1 -ReportPath $report -Stage 'p3-lock-attribution' -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $metric
$m=(Get-Content $metric -Raw|ConvertFrom-Json).metrics
[long]$ntrades=0
[long]::TryParse(([string]$m.total_trades -replace '[, ]',''),[ref]$ntrades)|Out-Null
$expected=@{2023=24;2024=27;2025=8;2026=8}[$Year]
if($ntrades -ne $expected){throw "Risk instrument modified execution: observed $ntrades expected $expected"}
# Read allowlisted summary/events from local terminal/agent journals; raw logs never published.
$files=@()
foreach($root in @((Join-Path $mt5Home 'Tester'),(Join-Path $mt5Home 'logs'))){
 if(Test-Path $root){
  $files+=@(Get-ChildItem $root -File -Recurse -Filter '*.log' -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 30)
 }
}
$summaryRows=@()
$eventRows=@()
foreach($file in $files){
 foreach($line in @(Get-Content $file.FullName -Tail 13000 -ErrorAction SilentlyContinue)){
  if($line -match 'XS1_RISK_LOCK_SUMMARY_V1;daily_only_bars=(\d+);total_only_bars=(\d+);both_bars=(\d+);unlocked_bars=(\d+);daily_events=(\d+);total_events=(\d+);daily_resets=(\d+);first_daily=(.*?);first_total=([\d. :]+)'){
   $summaryRows+=([ordered]@{daily_only_bars=[long]$Matches[1];total_only_bars=[long]$Matches[2];
     both_bars=[long]$Matches[3];unlocked_bars=[long]$Matches[4];daily_events=[long]$Matches[5];
     total_events=[long]$Matches[6];daily_resets=[long]$Matches[7];
     first_daily=$Matches[8];first_total=$Matches[9]})
  }
  if($line -match 'XS1_RISK_LOCK_EVENT_V1;kind=(daily_lock|total_lock|daily_reset);at=(20\d{2}\.\d\d\.\d\d \d\d:\d\d:\d\d);equity=([0-9.]+);peak=([0-9.]+)'){
   $eventRows+=([ordered]@{kind=$Matches[1];at=$Matches[2];equity=[double]::Parse($Matches[3],[Globalization.CultureInfo]::InvariantCulture);
     peak=[double]::Parse($Matches[4],[Globalization.CultureInfo]::InvariantCulture)})
  }
 }
}
if($summaryRows.Count -lt 1){throw 'Risk lock diagnostics missing from MT5 terminal journals'}
$summary=$summaryRows|Sort-Object {($_.daily_only_bars+$_.total_only_bars+$_.both_bars+$_.unlocked_bars)} -Descending|Select-Object -First 1
if(($summary.daily_only_bars+$summary.total_only_bars+$summary.both_bars+$summary.unlocked_bars) -lt 30000){throw 'Incomplete risk lock bar classification'}
$out=Join-Path $env:GITHUB_WORKSPACE "output/risk-lock-$Year.json"
[ordered]@{
 year=$Year;status='audited_fixed_baseline';risk_percent=1;daily_dd_percent=3;total_dd_percent=10
 model='M1_OHLC_synthetic';trades_unchanged=$true;closed_trades=$ntrades
 metrics=[ordered]@{net_profit_usd=$m.total_net_profit;equity_dd_maximal=$m.equity_drawdown_maximal;history_quality=$m.history_quality}
 lock_summary=$summary
 distinct_events=@($eventRows|Sort-Object kind,at -Unique)
 count_note='classified M5 bars after quote validity, not raw signal rejections'
 trade_real_funds_allowed=$false
}|ConvertTo-Json -Depth 6|Set-Content $out -Encoding UTF8
Write-Host "P3_LOCK_ATTRIBUTION year=$Year daily_only_bars=$($summary.daily_only_bars) total_only_bars=$($summary.total_only_bars) both=$($summary.both_bars) daily_events=$($summary.daily_events) total_events=$($summary.total_events) daily_resets=$($summary.daily_resets) trades=$ntrades"
Remove-Item $report,$config,$metric -Force -ErrorAction SilentlyContinue
