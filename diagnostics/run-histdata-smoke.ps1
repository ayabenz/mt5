$ErrorActionPreference='Stop'
$homePath=$env:MT5_HOME
if(-not $homePath -or -not (Test-Path (Join-Path $homePath 'terminal64.exe'))){throw 'HFM Demo MT5 not initialized'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'HFM Demo4 credentials missing'}
$terminal=Join-Path $homePath 'terminal64.exe'
$editor=Join-Path $homePath 'metaeditor64.exe'
$source=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\HistData_Smoke_Preflight.mq5'
$target=Join-Path $homePath 'MQL5\Scripts\HistData_Smoke_Preflight.mq5'
$preflight=Join-Path $homePath 'MQL5\Files\histdata-smoke-preflight.csv'
$log=Join-Path $env:RUNNER_TEMP 'histdata-smoke-compile.log'
$config=Join-Path $env:RUNNER_TEMP 'histdata-smoke-start.ini'
$report=Join-Path $env:GITHUB_WORKSPACE 'output\histdata-smoke-status.json'
$reportHtml=Join-Path $homePath 'histdata-smoke.htm'
$ea=Join-Path $homePath 'MQL5\Experts\XAUUSD_Scalper_V1.ex5'
$testSet=Join-Path $homePath 'MQL5\Profiles\Tester\technical.set'
$preflightProcess=$null
$testerProcess=$null
New-Item -ItemType Directory -Force (Split-Path $target -Parent),(Split-Path $report -Parent),(Split-Path $testSet -Parent) | Out-Null
Remove-Item $preflight,$log,$reportHtml,$config -Force -ErrorAction SilentlyContinue
try{
  Copy-Item $source $target -Force
  $p=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$target+'" /log:"'+$log+'"') -PassThru
  if(-not $p.WaitForExit(150000)){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue;throw 'HistData preflight compile timed out'}
  if(-not (Test-Path ([IO.Path]::ChangeExtension($target,'.ex5'))) -or
     -not (Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){
    throw 'HistData preflight script compile failed'
  }
  if(-not (Test-Path $ea)){throw 'EA must be compiled on this same runner first'}
  $count=Get-ChildItem -LiteralPath (Join-Path $homePath 'bases\Custom') -ErrorAction Stop -Recurse -File |
          Measure-Object
  if($count.Count -eq 0){throw 'Custom symbol restore contains no source files'}
  Write-Host "HISTDATA_SMOKE: restored Custom data present; file_count=$($count.Count)"
  $preflightIni=@"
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
Script=HistData_Smoke_Preflight
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
  Set-Content -LiteralPath $config -Value $preflightIni -Encoding Unicode
  $preflightProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(4)
  while((Get-Date) -lt $deadline -and -not (Test-Path $preflight)){
    Start-Sleep -Seconds 4
    $preflightProcess.Refresh()
    if($preflightProcess.HasExited){break}
  }
  if(-not (Test-Path $preflight)){throw 'HistData preflight did not execute: symbol/source not yet verified'}
  $rows=@(Import-Csv -LiteralPath $preflight)
  if($rows.Count -ne 1){throw 'Invalid preflight CSV'}
  $r=$rows[0]
  $ticks=[long]$r.tick_count
  $good=($r.symbol -ceq 'XAUUSD_HISTDATA' -and $r.found -eq '1' -and
        $r.custom -eq '1' -and $r.selected -eq '1' -and $ticks -gt 0)
  Write-Host "HISTDATA_SMOKE_PREFLIGHT custom=$($r.custom) selected=$($r.selected) ticks_20250305=$ticks trade_mode=$($r.trade_mode)"
  if(-not $good){throw 'No restored custom symbol/ticks: REFUSING tester fallback to HFM'}
  if($preflightProcess -and -not $preflightProcess.HasExited){Stop-Process -Id $preflightProcess.Id -Force -ErrorAction SilentlyContinue}
  Get-Process -Name terminal64 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
  Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\technical.set') $testSet -Force
  $setContent=Get-Content $testSet -Raw
  if($setContent -notmatch '(?m)^RiskPercent=1\.0\s*$' -or
     $setContent -notmatch '(?m)^RewardRisk=2\.0\s*$' -or
     $setContent -notmatch '(?m)^AllowTesterWithoutNews=true\s*$'){
    throw 'EA technical-only test settings differ from audited risk/news policy'
  }
  $configTester=Join-Path $env:RUNNER_TEMP 'histdata-smoke-tester.ini'
  $testerCfg=@"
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
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=technical.set
Symbol=XAUUSD_HISTDATA
Period=M5
Model=4
Optimization=0
FromDate=2025.03.03
ToDate=2025.03.09
Deposit=1000000
Currency=IDR
Leverage=1000
Report=histdata-smoke.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
  Set-Content $configTester -Value $testerCfg -Encoding Unicode
  $testerProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$configTester+'"') -PassThru
  $timeout=(Get-Date).AddMinutes(14)
  while(-not $testerProcess.HasExited){
    if((Get-Date) -gt $timeout){throw 'HistData smoke tester exceeded 14 minute safety limit'}
    Start-Sleep -Seconds 10
    $testerProcess.Refresh()
  }
  $hasReport=(Test-Path $reportHtml -PathType Leaf) -and ((Get-Item $reportHtml).Length -ge 1000)
  if($hasReport){
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $reportHtml -Stage 'histdata-smoke' -Symbol 'XAUUSD_HISTDATA' -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-smoke-metrics.json')
  }
  $safe=[ordered]@{
    workflow='HistData isolated technical-only smoke'
    custom_symbol='XAUUSD_HISTDATA'
    verified_custom_symbol=$true
    verified_tick_day='2025-03-05'
    verified_tick_count=$ticks
    test_window='2025-03-03 through 2025-03-09'
    tester_model_requested=4
    tester_real_tick_provenance_independently_confirmed=$false
    news_filter='NOT VALIDATED: explicit technical-only override AllowTesterWithoutNews=true'
    risk_percent=1
    reward_risk=2
    tester_report_present=$hasReport
    metrics_present=(Test-Path (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-smoke-metrics.json'))
    actual_profitability_validated=$false
    hfm_history_used_as_tick_source=$false
  }
  $safe|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HISTDATA_SMOKE_RESULT report_present=$hasReport symbol=XAUUSD_HISTDATA tick_preflight_count=$ticks"
  if(-not $hasReport){throw 'MT5 Strategy Tester did not generate HistData smoke report; no success claim'}
}finally{
  if($preflightProcess -and -not $preflightProcess.HasExited){Stop-Process -Id $preflightProcess.Id -Force -ErrorAction SilentlyContinue}
  if($testerProcess -and -not $testerProcess.HasExited){Stop-Process -Id $testerProcess.Id -Force -ErrorAction SilentlyContinue}
  Get-Process -Name terminal64 -ErrorAction SilentlyContinue|Stop-Process -Force -ErrorAction SilentlyContinue
  foreach($tempPath in @($config,$configTester,$reportHtml)){
    if(-not [string]::IsNullOrWhiteSpace($tempPath)){Remove-Item -LiteralPath $tempPath -Force -ErrorAction SilentlyContinue}
  }
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
