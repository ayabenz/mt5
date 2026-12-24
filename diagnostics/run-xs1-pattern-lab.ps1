param(
 [Parameter(Mandatory=$true)][ValidatePattern('^20\d{2}\.\d{2}\.\d{2}$')][string]$FromDate,
 [Parameter(Mandatory=$true)][ValidatePattern('^20\d{2}\.\d{2}\.\d{2}
$start=[datetime]::ParseExact($FromDate,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
$end=[datetime]::ParseExact($ToDate,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
if($start -gt $end -or $start -lt [datetime]'2023-02-01' -or $end -gt [datetime]'2025-04-30'){
 throw 'This automated Strategy 1 range test is TRAINING ONLY (Feb 2023–Apr 2025)'
}
$probeDay=$start
while($probeDay.DayOfWeek -in @([DayOfWeek]::Saturday,[DayOfWeek]::Sunday) -and $probeDay -le $end){$probeDay=$probeDay.AddDays(1)}
if($probeDay -gt $end){throw 'No weekday available to preflight'}
$probeNext=$probeDay.AddDays(1)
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
$report=Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-status.json'
$reportHtml=Join-Path $homePath 'histdata-xs1-pattern-lab.htm'
$ea=Join-Path $homePath 'MQL5\Experts\XAUUSD_HistData_Scalper_PatternLab.ex5'
$testSet=Join-Path $homePath 'MQL5\Profiles\Tester\histdata_patterns_$Variant.set'
$preflightProcess=$null
$testerProcess=$null
New-Item -ItemType Directory -Force (Split-Path $target -Parent),(Split-Path $report -Parent),(Split-Path $testSet -Parent) | Out-Null
Remove-Item $preflight,$log,$reportHtml,$config -Force -ErrorAction SilentlyContinue
try{
  $preflightSource=Get-Content -LiteralPath $source -Raw
  $preflightSource=$preflightSource.Replace("D'2025.03.05 00:00'","D'$($probeDay.ToString('yyyy.MM.dd')) 00:00'")
  $preflightSource=$preflightSource.Replace("D'2025.03.06 00:00'","D'$($probeNext.ToString('yyyy.MM.dd')) 00:00'")
  if($preflightSource.Contains("D'2025.03.05 00:00'") -and $probeDay -ne [datetime]'2025-03-05'){
    throw 'Preflight date patch failed'
  }
  [IO.File]::WriteAllText($target,$preflightSource,[Text.UTF8Encoding]::new($false))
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
  Write-Host "HISTDATA_SMOKE_PREFLIGHT custom=$($r.custom) selected=$($r.selected) verified_ticks=$ticks trade_mode=$($r.trade_mode)"
  if(-not $good){throw 'No restored custom symbol/ticks: REFUSING tester fallback to HFM'}
  # The preflight script calls TerminalClose(0); do not forcibly kill before
  # MT5 persists the newly registered symbol in its local database.
  if(-not $preflightProcess.WaitForExit(45000)){
    throw 'Preflight terminal did not close normally; custom-symbol registry cannot be trusted'
  }
  $preflightProcess.Refresh()
  Write-Host "HISTDATA_SMOKE_PREFLIGHT_EXIT exited_normally=true exit_code=$($preflightProcess.ExitCode)"
  if(@(Get-Process terminal64 -ErrorAction SilentlyContinue).Count -gt 0){
    throw 'Preflight terminal still alive; refuse to run tester concurrently'
  }
  Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\histdata_patterns_$Variant.set') $testSet -Force
  $setContent=Get-Content $testSet -Raw
  $flags=@{
    baseline=@('false','false','false')
    fvg=@('true','false','false')
    fibonacci=@('false','true','false')
    cross=@('false','false','true')
    combined=@('true','true','true')
  }
  $expected=$flags[$Variant]
  $flagNames=@('PatternUseFVG','PatternUseFib','PatternUseGoldenCross')
  for($i=0;$i -lt $flagNames.Count;$i++){
    $rx='(?m)^'+$flagNames[$i]+'='+$expected[$i]+'\s*
  if($setContent -notmatch '(?m)^FixedUSDIDRRate=18000\.0\s*$' -or
     $setContent -notmatch '(?m)^MaxSpreadPrice=0\.50\s*$' -or
     $setContent -notmatch '(?m)^RiskPercent=1\.0\s*$' -or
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
Expert=XAUUSD_HistData_Scalper_PatternLab.ex5
ExpertParameters=histdata_patterns_$Variant.set
Symbol=XAUUSD_HISTDATA
Period=M5
Model=4
Optimization=0
FromDate=$FromDate
ToDate=$ToDate
Deposit=6000000
Currency=IDR
Leverage=1000
Report=histdata-xs1-pattern-lab.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
  Set-Content $configTester -Value $testerCfg -Encoding Unicode
  $testerProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$configTester+'"') -PassThru
  $timeout=(Get-Date).AddMinutes(22)
  while(-not $testerProcess.HasExited){
    if((Get-Date) -gt $timeout){throw 'HistData smoke tester exceeded 22 minute safety limit'}
    Start-Sleep -Seconds 10
    $testerProcess.Refresh()
  }
  # Diagnostics contain counts and fixed category names only. Never upload raw
  # terminal logs or tester HTML containing broker/account details.
  $candidates=@()
  foreach($folder in @($homePath,(Join-Path $homePath 'Tester'))){
    if(Test-Path $folder){
      $candidates+=@(Get-ChildItem -LiteralPath $folder -File -ErrorAction SilentlyContinue |
                      Where-Object {$_.Extension -in @('.htm','.html')})
    }
  }
  $testerLogs=@()
  foreach($folder in @((Join-Path $homePath 'logs'),(Join-Path $homePath 'Tester\logs'))){
    if(Test-Path $folder){$testerLogs+=@(Get-ChildItem $folder -File -ErrorAction SilentlyContinue |
          Where-Object {$_.Extension -in @('.log','.txt')}|Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 2)}
  }
  $categories=[ordered]@{
    missing_history=0
    unknown_custom_symbol=0
    tester_expert_load_failure=0
    initialization_failure=0
    insufficient_margin_or_currency=0
    invalid_test_date=0
    tester_start_or_exit=0
  }
  $patterns=[ordered]@{
    missing_history='(?i)no history|history.*(missing|unavailable|not found|not synchronized)|ticks.*not found'
    unknown_custom_symbol='(?i)unknown symbol|symbol.*(not found|not exist|unavailable)'
    tester_expert_load_failure='(?i)expert.*(cannot load|not found|failed to load)|cannot load.*expert'
    initialization_failure='(?i)initialization failed|init failed|INIT_FAILED'
    insufficient_margin_or_currency='(?i)conversion rate|insufficient funds|not enough money|currency.*(not found|unavailable)'
    invalid_test_date='(?i)invalid.*date|start.*date|end.*date'
    tester_start_or_exit='(?i)tester.*(start|stop|finish)|testing.*(start|stop|finish)'
  }
  foreach($file in $testerLogs){
    try{
      $tail=@(Get-Content $file.FullName -Tail 1000 -ErrorAction Stop)
      foreach($line in $tail){
        foreach($category in $patterns.Keys){if($line -match $patterns[$category]){$categories[$category]++}}
      }
    }catch{}
  }
  $testerExit=$testerProcess.ExitCode
  Write-Host "HISTDATA_TESTER_DIAGNOSTICS exit_code=$testerExit report_candidates=$($candidates.Count) logs=$($testerLogs.Count)"
  foreach($category in $categories.Keys){Write-Host "HISTDATA_TESTER_DIAGNOSTICS category=$category count=$($categories[$category])"}
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
  $hasReport=(Test-Path $reportHtml -PathType Leaf) -and ((Get-Item $reportHtml).Length -ge 1000)
  if($hasReport){
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $reportHtml -Stage 'histdata-xs1-pattern-lab' -Symbol 'XAUUSD_HISTDATA' -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-metrics.json')
  }
  # Read only whitelisted aggregate EA diagnostics; no raw tester journal is shared.
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/extract-ea-counters.ps1') -TerminalHome $homePath -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-filter-counters.json')
  $safe=[ordered]@{
    workflow='HistData fixed-rate Strategy 1 training-only date-range test'
    custom_symbol='XAUUSD_HISTDATA'
    verified_custom_symbol=$true
    verified_tick_day=$probeDay.ToString('yyyy-MM-dd')
    verified_tick_count=$ticks
    test_window="$FromDate through $ToDate"
    tester_model_requested=4
    tester_real_tick_provenance_independently_confirmed=$false
    news_filter='NOT VALIDATED: explicit technical-only override AllowTesterWithoutNews=true'
    variant_expert='XAUUSD_HistData_Scalper_PatternLab.ex5'
    spread_price_threshold=0.50
    test_deposit_idr=6000000
    fixed_rate_for_risk_only=18000
    pattern_variant=$Variant
    risk_percent=1
    reward_risk=2
    tester_report_present=$hasReport
    tester_process_exit_code=$testerExit
    safe_diagnostic_categories=$categories
    potential_html_reports_found=$candidates.Count
    metrics_present=(Test-Path (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-metrics.json'))
    actual_profitability_validated=$false
    hfm_history_used_as_tick_source=$false
  }
  $safe|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HISTDATA_050_SMOKE_RESULT report_present=$hasReport symbol=XAUUSD_HISTDATA tick_preflight_count=$ticks"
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
)][string]$ToDate,
 [Parameter(Mandatory=$true)][ValidateSet('baseline','fvg','fibonacci','cross','combined')][string]$Variant
)
$start=[datetime]::ParseExact($FromDate,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
$end=[datetime]::ParseExact($ToDate,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
if($start -gt $end -or $start -lt [datetime]'2023-02-01' -or $end -gt [datetime]'2025-04-30'){
 throw 'This automated Strategy 1 range test is TRAINING ONLY (Feb 2023–Apr 2025)'
}
$probeDay=$start
while($probeDay.DayOfWeek -in @([DayOfWeek]::Saturday,[DayOfWeek]::Sunday) -and $probeDay -le $end){$probeDay=$probeDay.AddDays(1)}
if($probeDay -gt $end){throw 'No weekday available to preflight'}
$probeNext=$probeDay.AddDays(1)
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
$report=Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-status.json'
$reportHtml=Join-Path $homePath 'histdata-xs1-pattern-lab.htm'
$ea=Join-Path $homePath 'MQL5\Experts\XAUUSD_HistData_Scalper_PatternLab.ex5'
$testSet=Join-Path $homePath 'MQL5\Profiles\Tester\histdata_patterns_$Variant.set'
$preflightProcess=$null
$testerProcess=$null
New-Item -ItemType Directory -Force (Split-Path $target -Parent),(Split-Path $report -Parent),(Split-Path $testSet -Parent) | Out-Null
Remove-Item $preflight,$log,$reportHtml,$config -Force -ErrorAction SilentlyContinue
try{
  $preflightSource=Get-Content -LiteralPath $source -Raw
  $preflightSource=$preflightSource.Replace("D'2025.03.05 00:00'","D'$($probeDay.ToString('yyyy.MM.dd')) 00:00'")
  $preflightSource=$preflightSource.Replace("D'2025.03.06 00:00'","D'$($probeNext.ToString('yyyy.MM.dd')) 00:00'")
  if($preflightSource.Contains("D'2025.03.05 00:00'") -and $probeDay -ne [datetime]'2025-03-05'){
    throw 'Preflight date patch failed'
  }
  [IO.File]::WriteAllText($target,$preflightSource,[Text.UTF8Encoding]::new($false))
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
  Write-Host "HISTDATA_SMOKE_PREFLIGHT custom=$($r.custom) selected=$($r.selected) verified_ticks=$ticks trade_mode=$($r.trade_mode)"
  if(-not $good){throw 'No restored custom symbol/ticks: REFUSING tester fallback to HFM'}
  # The preflight script calls TerminalClose(0); do not forcibly kill before
  # MT5 persists the newly registered symbol in its local database.
  if(-not $preflightProcess.WaitForExit(45000)){
    throw 'Preflight terminal did not close normally; custom-symbol registry cannot be trusted'
  }
  $preflightProcess.Refresh()
  Write-Host "HISTDATA_SMOKE_PREFLIGHT_EXIT exited_normally=true exit_code=$($preflightProcess.ExitCode)"
  if(@(Get-Process terminal64 -ErrorAction SilentlyContinue).Count -gt 0){
    throw 'Preflight terminal still alive; refuse to run tester concurrently'
  }
  Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\histdata_patterns_$Variant.set') $testSet -Force
  $setContent=Get-Content $testSet -Raw
  if($setContent -notmatch '(?m)^FixedUSDIDRRate=18000\.0\s*$' -or
     $setContent -notmatch '(?m)^MaxSpreadPrice=0\.50\s*$' -or
     $setContent -notmatch '(?m)^RiskPercent=1\.0\s*$' -or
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
Expert=XAUUSD_HistData_Scalper_PatternLab.ex5
ExpertParameters=histdata_patterns_$Variant.set
Symbol=XAUUSD_HISTDATA
Period=M5
Model=4
Optimization=0
FromDate=$FromDate
ToDate=$ToDate
Deposit=6000000
Currency=IDR
Leverage=1000
Report=histdata-xs1-pattern-lab.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
  Set-Content $configTester -Value $testerCfg -Encoding Unicode
  $testerProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$configTester+'"') -PassThru
  $timeout=(Get-Date).AddMinutes(22)
  while(-not $testerProcess.HasExited){
    if((Get-Date) -gt $timeout){throw 'HistData smoke tester exceeded 22 minute safety limit'}
    Start-Sleep -Seconds 10
    $testerProcess.Refresh()
  }
  # Diagnostics contain counts and fixed category names only. Never upload raw
  # terminal logs or tester HTML containing broker/account details.
  $candidates=@()
  foreach($folder in @($homePath,(Join-Path $homePath 'Tester'))){
    if(Test-Path $folder){
      $candidates+=@(Get-ChildItem -LiteralPath $folder -File -ErrorAction SilentlyContinue |
                      Where-Object {$_.Extension -in @('.htm','.html')})
    }
  }
  $testerLogs=@()
  foreach($folder in @((Join-Path $homePath 'logs'),(Join-Path $homePath 'Tester\logs'))){
    if(Test-Path $folder){$testerLogs+=@(Get-ChildItem $folder -File -ErrorAction SilentlyContinue |
          Where-Object {$_.Extension -in @('.log','.txt')}|Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 2)}
  }
  $categories=[ordered]@{
    missing_history=0
    unknown_custom_symbol=0
    tester_expert_load_failure=0
    initialization_failure=0
    insufficient_margin_or_currency=0
    invalid_test_date=0
    tester_start_or_exit=0
  }
  $patterns=[ordered]@{
    missing_history='(?i)no history|history.*(missing|unavailable|not found|not synchronized)|ticks.*not found'
    unknown_custom_symbol='(?i)unknown symbol|symbol.*(not found|not exist|unavailable)'
    tester_expert_load_failure='(?i)expert.*(cannot load|not found|failed to load)|cannot load.*expert'
    initialization_failure='(?i)initialization failed|init failed|INIT_FAILED'
    insufficient_margin_or_currency='(?i)conversion rate|insufficient funds|not enough money|currency.*(not found|unavailable)'
    invalid_test_date='(?i)invalid.*date|start.*date|end.*date'
    tester_start_or_exit='(?i)tester.*(start|stop|finish)|testing.*(start|stop|finish)'
  }
  foreach($file in $testerLogs){
    try{
      $tail=@(Get-Content $file.FullName -Tail 1000 -ErrorAction Stop)
      foreach($line in $tail){
        foreach($category in $patterns.Keys){if($line -match $patterns[$category]){$categories[$category]++}}
      }
    }catch{}
  }
  $testerExit=$testerProcess.ExitCode
  Write-Host "HISTDATA_TESTER_DIAGNOSTICS exit_code=$testerExit report_candidates=$($candidates.Count) logs=$($testerLogs.Count)"
  foreach($category in $categories.Keys){Write-Host "HISTDATA_TESTER_DIAGNOSTICS category=$category count=$($categories[$category])"}
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
  $hasReport=(Test-Path $reportHtml -PathType Leaf) -and ((Get-Item $reportHtml).Length -ge 1000)
  if($hasReport){
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $reportHtml -Stage 'histdata-xs1-pattern-lab' -Symbol 'XAUUSD_HISTDATA' -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-metrics.json')
  }
  # Read only whitelisted aggregate EA diagnostics; no raw tester journal is shared.
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/extract-ea-counters.ps1') -TerminalHome $homePath -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-filter-counters.json')
  $safe=[ordered]@{
    workflow='HistData fixed-rate Strategy 1 training-only date-range test'
    custom_symbol='XAUUSD_HISTDATA'
    verified_custom_symbol=$true
    verified_tick_day=$probeDay.ToString('yyyy-MM-dd')
    verified_tick_count=$ticks
    test_window="$FromDate through $ToDate"
    tester_model_requested=4
    tester_real_tick_provenance_independently_confirmed=$false
    news_filter='NOT VALIDATED: explicit technical-only override AllowTesterWithoutNews=true'
    variant_expert='XAUUSD_HistData_Scalper_PatternLab.ex5'
    spread_price_threshold=0.50
    test_deposit_idr=6000000
    fixed_rate_for_risk_only=18000
    risk_percent=1
    reward_risk=2
    tester_report_present=$hasReport
    tester_process_exit_code=$testerExit
    safe_diagnostic_categories=$categories
    potential_html_reports_found=$candidates.Count
    metrics_present=(Test-Path (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-metrics.json'))
    actual_profitability_validated=$false
    hfm_history_used_as_tick_source=$false
  }
  $safe|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HISTDATA_050_SMOKE_RESULT report_present=$hasReport symbol=XAUUSD_HISTDATA tick_preflight_count=$ticks"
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

    if($setContent -notmatch $rx){throw "Pattern variant $Variant flag validation failed"}
  }
  if($setContent -notmatch '(?m)^FixedUSDIDRRate=18000\.0\s*$' -or
     $setContent -notmatch '(?m)^MaxSpreadPrice=0\.50\s*$' -or
     $setContent -notmatch '(?m)^RiskPercent=1\.0\s*$' -or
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
Expert=XAUUSD_HistData_Scalper_PatternLab.ex5
ExpertParameters=histdata_patterns_$Variant.set
Symbol=XAUUSD_HISTDATA
Period=M5
Model=4
Optimization=0
FromDate=$FromDate
ToDate=$ToDate
Deposit=6000000
Currency=IDR
Leverage=1000
Report=histdata-xs1-pattern-lab.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
  Set-Content $configTester -Value $testerCfg -Encoding Unicode
  $testerProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$configTester+'"') -PassThru
  $timeout=(Get-Date).AddMinutes(22)
  while(-not $testerProcess.HasExited){
    if((Get-Date) -gt $timeout){throw 'HistData smoke tester exceeded 22 minute safety limit'}
    Start-Sleep -Seconds 10
    $testerProcess.Refresh()
  }
  # Diagnostics contain counts and fixed category names only. Never upload raw
  # terminal logs or tester HTML containing broker/account details.
  $candidates=@()
  foreach($folder in @($homePath,(Join-Path $homePath 'Tester'))){
    if(Test-Path $folder){
      $candidates+=@(Get-ChildItem -LiteralPath $folder -File -ErrorAction SilentlyContinue |
                      Where-Object {$_.Extension -in @('.htm','.html')})
    }
  }
  $testerLogs=@()
  foreach($folder in @((Join-Path $homePath 'logs'),(Join-Path $homePath 'Tester\logs'))){
    if(Test-Path $folder){$testerLogs+=@(Get-ChildItem $folder -File -ErrorAction SilentlyContinue |
          Where-Object {$_.Extension -in @('.log','.txt')}|Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 2)}
  }
  $categories=[ordered]@{
    missing_history=0
    unknown_custom_symbol=0
    tester_expert_load_failure=0
    initialization_failure=0
    insufficient_margin_or_currency=0
    invalid_test_date=0
    tester_start_or_exit=0
  }
  $patterns=[ordered]@{
    missing_history='(?i)no history|history.*(missing|unavailable|not found|not synchronized)|ticks.*not found'
    unknown_custom_symbol='(?i)unknown symbol|symbol.*(not found|not exist|unavailable)'
    tester_expert_load_failure='(?i)expert.*(cannot load|not found|failed to load)|cannot load.*expert'
    initialization_failure='(?i)initialization failed|init failed|INIT_FAILED'
    insufficient_margin_or_currency='(?i)conversion rate|insufficient funds|not enough money|currency.*(not found|unavailable)'
    invalid_test_date='(?i)invalid.*date|start.*date|end.*date'
    tester_start_or_exit='(?i)tester.*(start|stop|finish)|testing.*(start|stop|finish)'
  }
  foreach($file in $testerLogs){
    try{
      $tail=@(Get-Content $file.FullName -Tail 1000 -ErrorAction Stop)
      foreach($line in $tail){
        foreach($category in $patterns.Keys){if($line -match $patterns[$category]){$categories[$category]++}}
      }
    }catch{}
  }
  $testerExit=$testerProcess.ExitCode
  Write-Host "HISTDATA_TESTER_DIAGNOSTICS exit_code=$testerExit report_candidates=$($candidates.Count) logs=$($testerLogs.Count)"
  foreach($category in $categories.Keys){Write-Host "HISTDATA_TESTER_DIAGNOSTICS category=$category count=$($categories[$category])"}
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
  $hasReport=(Test-Path $reportHtml -PathType Leaf) -and ((Get-Item $reportHtml).Length -ge 1000)
  if($hasReport){
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $reportHtml -Stage 'histdata-xs1-pattern-lab' -Symbol 'XAUUSD_HISTDATA' -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-metrics.json')
  }
  # Read only whitelisted aggregate EA diagnostics; no raw tester journal is shared.
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/extract-ea-counters.ps1') -TerminalHome $homePath -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-filter-counters.json')
  $safe=[ordered]@{
    workflow='HistData fixed-rate Strategy 1 training-only date-range test'
    custom_symbol='XAUUSD_HISTDATA'
    verified_custom_symbol=$true
    verified_tick_day=$probeDay.ToString('yyyy-MM-dd')
    verified_tick_count=$ticks
    test_window="$FromDate through $ToDate"
    tester_model_requested=4
    tester_real_tick_provenance_independently_confirmed=$false
    news_filter='NOT VALIDATED: explicit technical-only override AllowTesterWithoutNews=true'
    variant_expert='XAUUSD_HistData_Scalper_PatternLab.ex5'
    spread_price_threshold=0.50
    test_deposit_idr=6000000
    fixed_rate_for_risk_only=18000
    risk_percent=1
    reward_risk=2
    tester_report_present=$hasReport
    tester_process_exit_code=$testerExit
    safe_diagnostic_categories=$categories
    potential_html_reports_found=$candidates.Count
    metrics_present=(Test-Path (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-metrics.json'))
    actual_profitability_validated=$false
    hfm_history_used_as_tick_source=$false
  }
  $safe|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HISTDATA_050_SMOKE_RESULT report_present=$hasReport symbol=XAUUSD_HISTDATA tick_preflight_count=$ticks"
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
)][string]$ToDate,
 [Parameter(Mandatory=$true)][ValidateSet('baseline','fvg','fibonacci','cross','combined')][string]$Variant
)
$start=[datetime]::ParseExact($FromDate,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
$end=[datetime]::ParseExact($ToDate,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
if($start -gt $end -or $start -lt [datetime]'2023-02-01' -or $end -gt [datetime]'2025-04-30'){
 throw 'This automated Strategy 1 range test is TRAINING ONLY (Feb 2023–Apr 2025)'
}
$probeDay=$start
while($probeDay.DayOfWeek -in @([DayOfWeek]::Saturday,[DayOfWeek]::Sunday) -and $probeDay -le $end){$probeDay=$probeDay.AddDays(1)}
if($probeDay -gt $end){throw 'No weekday available to preflight'}
$probeNext=$probeDay.AddDays(1)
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
$report=Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-status.json'
$reportHtml=Join-Path $homePath 'histdata-xs1-pattern-lab.htm'
$ea=Join-Path $homePath 'MQL5\Experts\XAUUSD_HistData_Scalper_PatternLab.ex5'
$testSet=Join-Path $homePath 'MQL5\Profiles\Tester\histdata_patterns_$Variant.set'
$preflightProcess=$null
$testerProcess=$null
New-Item -ItemType Directory -Force (Split-Path $target -Parent),(Split-Path $report -Parent),(Split-Path $testSet -Parent) | Out-Null
Remove-Item $preflight,$log,$reportHtml,$config -Force -ErrorAction SilentlyContinue
try{
  $preflightSource=Get-Content -LiteralPath $source -Raw
  $preflightSource=$preflightSource.Replace("D'2025.03.05 00:00'","D'$($probeDay.ToString('yyyy.MM.dd')) 00:00'")
  $preflightSource=$preflightSource.Replace("D'2025.03.06 00:00'","D'$($probeNext.ToString('yyyy.MM.dd')) 00:00'")
  if($preflightSource.Contains("D'2025.03.05 00:00'") -and $probeDay -ne [datetime]'2025-03-05'){
    throw 'Preflight date patch failed'
  }
  [IO.File]::WriteAllText($target,$preflightSource,[Text.UTF8Encoding]::new($false))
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
  Write-Host "HISTDATA_SMOKE_PREFLIGHT custom=$($r.custom) selected=$($r.selected) verified_ticks=$ticks trade_mode=$($r.trade_mode)"
  if(-not $good){throw 'No restored custom symbol/ticks: REFUSING tester fallback to HFM'}
  # The preflight script calls TerminalClose(0); do not forcibly kill before
  # MT5 persists the newly registered symbol in its local database.
  if(-not $preflightProcess.WaitForExit(45000)){
    throw 'Preflight terminal did not close normally; custom-symbol registry cannot be trusted'
  }
  $preflightProcess.Refresh()
  Write-Host "HISTDATA_SMOKE_PREFLIGHT_EXIT exited_normally=true exit_code=$($preflightProcess.ExitCode)"
  if(@(Get-Process terminal64 -ErrorAction SilentlyContinue).Count -gt 0){
    throw 'Preflight terminal still alive; refuse to run tester concurrently'
  }
  Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\histdata_patterns_$Variant.set') $testSet -Force
  $setContent=Get-Content $testSet -Raw
  if($setContent -notmatch '(?m)^FixedUSDIDRRate=18000\.0\s*$' -or
     $setContent -notmatch '(?m)^MaxSpreadPrice=0\.50\s*$' -or
     $setContent -notmatch '(?m)^RiskPercent=1\.0\s*$' -or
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
Expert=XAUUSD_HistData_Scalper_PatternLab.ex5
ExpertParameters=histdata_patterns_$Variant.set
Symbol=XAUUSD_HISTDATA
Period=M5
Model=4
Optimization=0
FromDate=$FromDate
ToDate=$ToDate
Deposit=6000000
Currency=IDR
Leverage=1000
Report=histdata-xs1-pattern-lab.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
  Set-Content $configTester -Value $testerCfg -Encoding Unicode
  $testerProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$configTester+'"') -PassThru
  $timeout=(Get-Date).AddMinutes(22)
  while(-not $testerProcess.HasExited){
    if((Get-Date) -gt $timeout){throw 'HistData smoke tester exceeded 22 minute safety limit'}
    Start-Sleep -Seconds 10
    $testerProcess.Refresh()
  }
  # Diagnostics contain counts and fixed category names only. Never upload raw
  # terminal logs or tester HTML containing broker/account details.
  $candidates=@()
  foreach($folder in @($homePath,(Join-Path $homePath 'Tester'))){
    if(Test-Path $folder){
      $candidates+=@(Get-ChildItem -LiteralPath $folder -File -ErrorAction SilentlyContinue |
                      Where-Object {$_.Extension -in @('.htm','.html')})
    }
  }
  $testerLogs=@()
  foreach($folder in @((Join-Path $homePath 'logs'),(Join-Path $homePath 'Tester\logs'))){
    if(Test-Path $folder){$testerLogs+=@(Get-ChildItem $folder -File -ErrorAction SilentlyContinue |
          Where-Object {$_.Extension -in @('.log','.txt')}|Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 2)}
  }
  $categories=[ordered]@{
    missing_history=0
    unknown_custom_symbol=0
    tester_expert_load_failure=0
    initialization_failure=0
    insufficient_margin_or_currency=0
    invalid_test_date=0
    tester_start_or_exit=0
  }
  $patterns=[ordered]@{
    missing_history='(?i)no history|history.*(missing|unavailable|not found|not synchronized)|ticks.*not found'
    unknown_custom_symbol='(?i)unknown symbol|symbol.*(not found|not exist|unavailable)'
    tester_expert_load_failure='(?i)expert.*(cannot load|not found|failed to load)|cannot load.*expert'
    initialization_failure='(?i)initialization failed|init failed|INIT_FAILED'
    insufficient_margin_or_currency='(?i)conversion rate|insufficient funds|not enough money|currency.*(not found|unavailable)'
    invalid_test_date='(?i)invalid.*date|start.*date|end.*date'
    tester_start_or_exit='(?i)tester.*(start|stop|finish)|testing.*(start|stop|finish)'
  }
  foreach($file in $testerLogs){
    try{
      $tail=@(Get-Content $file.FullName -Tail 1000 -ErrorAction Stop)
      foreach($line in $tail){
        foreach($category in $patterns.Keys){if($line -match $patterns[$category]){$categories[$category]++}}
      }
    }catch{}
  }
  $testerExit=$testerProcess.ExitCode
  Write-Host "HISTDATA_TESTER_DIAGNOSTICS exit_code=$testerExit report_candidates=$($candidates.Count) logs=$($testerLogs.Count)"
  foreach($category in $categories.Keys){Write-Host "HISTDATA_TESTER_DIAGNOSTICS category=$category count=$($categories[$category])"}
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
  $hasReport=(Test-Path $reportHtml -PathType Leaf) -and ((Get-Item $reportHtml).Length -ge 1000)
  if($hasReport){
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $reportHtml -Stage 'histdata-xs1-pattern-lab' -Symbol 'XAUUSD_HISTDATA' -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-metrics.json')
  }
  # Read only whitelisted aggregate EA diagnostics; no raw tester journal is shared.
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/extract-ea-counters.ps1') -TerminalHome $homePath -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-filter-counters.json')
  $safe=[ordered]@{
    workflow='HistData fixed-rate Strategy 1 training-only date-range test'
    custom_symbol='XAUUSD_HISTDATA'
    verified_custom_symbol=$true
    verified_tick_day=$probeDay.ToString('yyyy-MM-dd')
    verified_tick_count=$ticks
    test_window="$FromDate through $ToDate"
    tester_model_requested=4
    tester_real_tick_provenance_independently_confirmed=$false
    news_filter='NOT VALIDATED: explicit technical-only override AllowTesterWithoutNews=true'
    variant_expert='XAUUSD_HistData_Scalper_PatternLab.ex5'
    spread_price_threshold=0.50
    test_deposit_idr=6000000
    fixed_rate_for_risk_only=18000
    risk_percent=1
    reward_risk=2
    tester_report_present=$hasReport
    tester_process_exit_code=$testerExit
    safe_diagnostic_categories=$categories
    potential_html_reports_found=$candidates.Count
    metrics_present=(Test-Path (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-xs1-pattern-lab-metrics.json'))
    actual_profitability_validated=$false
    hfm_history_used_as_tick_source=$false
  }
  $safe|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HISTDATA_050_SMOKE_RESULT report_present=$hasReport symbol=XAUUSD_HISTDATA tick_preflight_count=$ticks"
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
