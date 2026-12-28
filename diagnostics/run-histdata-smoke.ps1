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
$ea=Join-Path $homePath 'MQL5\Experts\Rampok_Broker.ex5'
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
  Write-Host "HISTDATA_SMOKE_RATES bars_m1=$($r.bars_m1) bars_m5=$($r.bars_m5)"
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
  Write-Host 'Opaque EX5: default EA parameters; news filtering and risk parameters not externally verified.'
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
Expert=Rampok_Broker.ex5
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
  # Control EA uses the identical restored custom symbol, model, period and dates.
  # It never submits trades; the comparison isolates tester/history from opaque EA restrictions.
  $controlSrc=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\HistData_Control_EA.mq5'
  $controlDst=Join-Path $homePath 'MQL5\Experts\HistData_Control_EA.mq5'
  $controlLog=Join-Path $env:RUNNER_TEMP 'histdata-control-compile.log'
  Copy-Item $controlSrc $controlDst -Force
  $controlCompiler=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$controlDst+'" /log:"'+$controlLog+'"') -PassThru
  if(-not $controlCompiler.WaitForExit(150000)){throw 'Control EA compile timed out'}
  if(-not (Test-Path ([IO.Path]::ChangeExtension($controlDst,'.ex5'))) -or
     -not (Test-Path $controlLog) -or (Get-Content $controlLog -Raw) -notmatch '(?i)\b0 errors?\b'){
    throw 'Control EA failed to compile'
  }
  $controlIni=Join-Path $env:RUNNER_TEMP 'histdata-control.ini'
  $controlHtml=Join-Path $homePath 'histdata-control.htm'
  $controlConfig=$testerCfg.Replace('Expert=Rampok_Broker.ex5','Expert=HistData_Control_EA.ex5').Replace('Report=histdata-smoke.htm','Report=histdata-control.htm')
  Set-Content $controlIni -Value $controlConfig -Encoding Unicode
  $controlProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$controlIni+'"') -PassThru
  if(-not $controlProcess.WaitForExit(180000)){
    Stop-Process -Id $controlProcess.Id -Force -ErrorAction SilentlyContinue
    throw 'Control EA tester timed out'
  }
  if(-not (Test-Path $controlHtml) -or (Get-Item $controlHtml).Length -lt 1000){
    throw 'Control EA MT5 tester produced no report'
  }
  $controlMetrics=Join-Path $env:GITHUB_WORKSPACE 'output\histdata-control-metrics.json'
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $controlHtml -Stage 'histdata-control' -Symbol 'XAUUSD_HISTDATA' -OutPath $controlMetrics
  $ctrl=Get-Content $controlMetrics -Raw|ConvertFrom-Json
  $controlBars=0L
  $controlTicks=0L
  [long]::TryParse(([string]$ctrl.metrics.bars -replace '[, ]',''),[ref]$controlBars)|Out-Null
  [long]::TryParse(([string]$ctrl.metrics.ticks -replace '[, ]',''),[ref]$controlTicks)|Out-Null
  Write-Host "HISTDATA_CONTROL_TEST bars=$controlBars ticks=$controlTicks"
  Remove-Item $controlHtml,$controlIni -Force -ErrorAction SilentlyContinue
  if($controlBars -le 0 -or $controlTicks -le 0){
    throw 'Control EA also processed zero bars/ticks: tester/history configuration problem'
  }
  # Native HFM broker symbol A/B comparison: same EA and March 2025 window,
  # no custom symbol conversion, no real trading or raw account report uploads.
  $brokerResults=Join-Path $env:GITHUB_WORKSPACE 'output\\rampok-native-comparison.json'
  $nativeResults=[ordered]@{
    symbol='XAUUSD'
    timeframe='M5'
    model_requested=4
    date_from='2025.03.03'
    date_to='2025.03.09'
    control=[ordered]@{report_present=$false;bars=0;ticks=0;trades=0}
    rampok=[ordered]@{report_present=$false;bars=0;ticks=0;trades=0}
    verdict='not_tested'
    tick_provenance_confirmed=$false
  }
  foreach($variant in @('control','rampok')){
    $iniNative=Join-Path $env:RUNNER_TEMP "rampok-native-$variant.ini"
    $htmlNative=Join-Path $homePath "rampok-native-$variant.htm"
    $expertName=if($variant -eq 'control'){'HistData_Control_EA.ex5'}else{'Rampok_Broker.ex5'}
    $baseCfg=$testerCfg.Replace('Symbol=XAUUSD_HISTDATA','Symbol=XAUUSD')
    $baseCfg=$baseCfg.Replace('Expert=Rampok_Broker.ex5',"Expert=$expertName")
    $baseCfg=$baseCfg.Replace('Report=histdata-smoke.htm',"Report=rampok-native-$variant.htm")
    Remove-Item $htmlNative -Force -ErrorAction SilentlyContinue
    Set-Content -LiteralPath $iniNative -Value $baseCfg -Encoding Unicode
    $nativeProcess=$null
    try{
      $nativeProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$iniNative+'"') -PassThru
      if(-not $nativeProcess.WaitForExit(180000)){
        Stop-Process -Id $nativeProcess.Id -Force -ErrorAction SilentlyContinue
        Write-Host "RAMPOK_NATIVE_TEST variant=$variant timeout=true"
        continue
      }
      $validReport=(Test-Path $htmlNative -PathType Leaf) -and ((Get-Item $htmlNative).Length -ge 1000)
      $nativeResults[$variant].report_present=$validReport
      if($validReport){
        $metricsPath=Join-Path $env:GITHUB_WORKSPACE "output\\rampok-native-$variant-metrics.json"
        & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $htmlNative -Stage "native-$variant" -Symbol 'XAUUSD' -OutPath $metricsPath
        $met=Get-Content -LiteralPath $metricsPath -Raw|ConvertFrom-Json
        foreach($metricName in @('bars','ticks','total_trades')){
          $number=0L
          [long]::TryParse(([string]$met.metrics.$metricName -replace '[, ]',''),[ref]$number)|Out-Null
          $key=if($metricName -eq 'total_trades'){'trades'}else{$metricName}
          $nativeResults[$variant][$key]=$number
        }
      }
      Write-Host "RAMPOK_NATIVE_TEST variant=$variant report=$validReport bars=$($nativeResults[$variant].bars) ticks=$($nativeResults[$variant].ticks) trades=$($nativeResults[$variant].trades)"
    } finally {
      if($nativeProcess -and -not $nativeProcess.HasExited){Stop-Process -Id $nativeProcess.Id -Force -ErrorAction SilentlyContinue}
      Remove-Item $iniNative,$htmlNative -Force -ErrorAction SilentlyContinue
    }
  }
  if($nativeResults.control.bars -gt 0 -and $nativeResults.control.ticks -gt 0){
    if($nativeResults.rampok.bars -gt 0 -and $nativeResults.rampok.ticks -gt 0){
      $nativeResults.verdict='both_processed_data'
    } else {
      $nativeResults.verdict='broker_data_works_but_rampok_does_not_process'
    }
  } else {
    $nativeResults.verdict='broker_native_history_not_proven'
  }
  $nativeResults|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $brokerResults -Encoding UTF8
  Write-Host "RAMPOK_NATIVE_VERDICT $($nativeResults.verdict)"
  $testerProcess=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$configTester+'"') -PassThru
  $timeout=(Get-Date).AddMinutes(14)
  while(-not $testerProcess.HasExited){
    if((Get-Date) -gt $timeout){throw 'HistData smoke tester exceeded 14 minute safety limit'}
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
  foreach($folder in @((Join-Path $homePath 'logs'),(Join-Path $homePath 'Tester\logs'),(Join-Path $homePath 'MQL5\Logs'))){
    if(Test-Path $folder){$testerLogs+=@(Get-ChildItem $folder -File -ErrorAction SilentlyContinue |
          Where-Object {$_.Extension -in @('.log','.txt')}|Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 3)}
  }
  $agentDirectories=@(Get-ChildItem (Join-Path $homePath 'Tester') -Directory -ErrorAction SilentlyContinue | Where-Object {$_.Name -like 'Agent*'} | Select-Object -First 8)
  foreach($agent in $agentDirectories){
    $folder=Join-Path $agent.FullName 'logs'
    if(Test-Path $folder){$testerLogs+=@(Get-ChildItem $folder -File -ErrorAction SilentlyContinue |
          Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 2)}
  }
  $categories=[ordered]@{
    missing_history=0
    unknown_custom_symbol=0
    tester_expert_load_failure=0
    initialization_failure=0
    insufficient_margin_or_currency=0
    invalid_test_date=0
    tester_start_or_exit=0
    ea_license_or_market_restriction=0
    ea_symbol_or_timeframe_restriction=0
    ea_testing_prohibited=0
    ea_uninitialization=0
    ea_dependency_or_dll_failure=0
    ea_runtime_exception=0
    agent_test_aborted=0
  }
  $patterns=[ordered]@{
    missing_history='(?i)no history|history.*(missing|unavailable|not found|not synchronized)|ticks.*not found'
    unknown_custom_symbol='(?i)unknown symbol|symbol.*(not found|not exist|unavailable)'
    tester_expert_load_failure='(?i)expert.*(cannot load|not found|failed to load)|cannot load.*expert'
    initialization_failure='(?i)initialization failed|init failed|INIT_FAILED'
    insufficient_margin_or_currency='(?i)conversion rate|insufficient funds|not enough money|currency.*(not found|unavailable)'
    invalid_test_date='(?i)invalid.*date|start.*date|end.*date'
    tester_start_or_exit='(?i)tester.*(start|stop|finish)|testing.*(start|stop|finish)'
    ea_license_or_market_restriction='(?i)license|licence|activation|market product|invalid purchase|expired product|validation failed'
    ea_symbol_or_timeframe_restriction='(?i)wrong symbol|invalid symbol|unsupported symbol|only.*XAUUSD|symbol not allowed|wrong timeframe|invalid period'
    ea_testing_prohibited='(?i)testing (is |not )?(disabled|prohibited|forbidden)|cannot be tested|tester not allowed'
    ea_uninitialization='(?i)uninit reason|deinitializ|initialization (cancelled|failed)|OnInit failed'
    ea_dependency_or_dll_failure='(?i)DLL.*(disabled|prohibited|failed)|cannot load library|cannot load indicator|dependent file|file not found'
    ea_runtime_exception='(?i)critical runtime error|array out of range|zero divide|access violation|invalid pointer'
    agent_test_aborted='(?i)tester.*abort|test.*cancel|test.*stopped by|testing terminated'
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
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $reportHtml -Stage 'histdata-smoke' -Symbol 'XAUUSD_HISTDATA' -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-smoke-metrics.json')
  }
  # Read only whitelisted aggregate EA diagnostics; no raw tester journal is shared.
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/extract-ea-counters.ps1') -TerminalHome $homePath -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-smoke-filter-counters.json')
  $safe=[ordered]@{
    workflow='HistData isolated technical-only smoke'
    custom_symbol='XAUUSD_HISTDATA'
    verified_custom_symbol=$true
    verified_tick_day='2025-03-05'
    verified_tick_count=$ticks
    preflight_bars_m1=$r.bars_m1
    preflight_bars_m5=$r.bars_m5
    test_window='2025-03-03 through 2025-03-09'
    tester_model_requested=4
    tester_real_tick_provenance_independently_confirmed=$false
    news_filter='NOT VALIDATED: third-party EX5 defaults'
    risk_settings='NOT VALIDATED: opaque third-party EX5'
    tester_report_present=$hasReport
    tester_process_exit_code=$testerExit
    safe_diagnostic_categories=$categories
    potential_html_reports_found=$candidates.Count
    metrics_present=(Test-Path (Join-Path $env:GITHUB_WORKSPACE 'output\histdata-smoke-metrics.json'))
    actual_profitability_validated=$false
    hfm_history_used_as_tick_source=$false
  }
  $safe|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HISTDATA_SMOKE_RESULT report_present=$hasReport symbol=XAUUSD_HISTDATA tick_preflight_count=$ticks"
  if(-not $hasReport){throw 'MT5 Strategy Tester did not generate HistData smoke report; no success claim'}
  $metricPath=Join-Path $env:GITHUB_WORKSPACE 'output\histdata-smoke-metrics.json'
  $metrics=Get-Content -LiteralPath $metricPath -Raw | ConvertFrom-Json
  $bars=0L
  $tickCount=0L
  [long]::TryParse(([string]$metrics.metrics.bars -replace '[, ]',''),[ref]$bars)|Out-Null
  [long]::TryParse(([string]$metrics.metrics.ticks -replace '[, ]',''),[ref]$tickCount)|Out-Null
  if($bars -le 0 -or $tickCount -le 0){throw 'Invalid MT5 HistData test: no processed bars/ticks'}
  Write-Host "RAMPOK_HISTDATA_VALIDATED bars=$bars ticks=$tickCount"
}finally{
  if($preflightProcess -and -not $preflightProcess.HasExited){Stop-Process -Id $preflightProcess.Id -Force -ErrorAction SilentlyContinue}
  if($testerProcess -and -not $testerProcess.HasExited){Stop-Process -Id $testerProcess.Id -Force -ErrorAction SilentlyContinue}
  Get-Process -Name terminal64 -ErrorAction SilentlyContinue|Stop-Process -Force -ErrorAction SilentlyContinue
  foreach($tempPath in @($config,$configTester,$reportHtml)){
    if(-not [string]::IsNullOrWhiteSpace($tempPath)){Remove-Item -LiteralPath $tempPath -Force -ErrorAction SilentlyContinue}
  }
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
