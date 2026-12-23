$ErrorActionPreference='Stop'
if(-not $env:MT5_HOME){throw 'MT5_HOME not initialized'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'HFM demo credentials missing'}
$terminalHome=$env:MT5_HOME
$source=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\ForceTickSyncEA_HFM_2026Q1.mq5'
$destination=Join-Path $terminalHome 'MQL5\Experts\ForceTickSyncEA_HFM_2026Q1.mq5'
$binary=[IO.Path]::ChangeExtension($destination,'.ex5')
$compilerLog=Join-Path $env:RUNNER_TEMP 'force-tick-ea-compile.log'
$config=Join-Path $env:RUNNER_TEMP 'force-tick-ea-demo.ini'
$commonCsv=Join-Path $env:APPDATA 'MetaQuotes\Terminal\Common\Files\force-tick-ea-results.csv'
$report=Join-Path $env:GITHUB_WORKSPACE 'output\hfm-force-tick-ea-2026q1.json'
$terminal=Join-Path $terminalHome 'terminal64.exe'
$proc=$null
New-Item -ItemType Directory -Force (Split-Path $destination -Parent),(Split-Path $report -Parent) | Out-Null
Remove-Item -LiteralPath $binary,$compilerLog,$commonCsv,$config -Force -ErrorAction SilentlyContinue
try {
  Copy-Item -LiteralPath $source -Destination $destination -Force
  $editor=Join-Path $terminalHome 'metaeditor64.exe'
  $p=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$destination+'" /log:"'+$compilerLog+'"') -PassThru
  if(-not $p.WaitForExit(180000)){
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    throw 'ForceTickSyncEA compile timed out'
  }
  if(-not (Test-Path $compilerLog) -or -not (Test-Path $binary)){throw 'ForceTickSyncEA EX5 or compiler log missing'}
  $text=Get-Content -LiteralPath $compilerLog -Raw
  if($text -notmatch '(?i)\b0 errors?\b'){
    Write-Host 'MQL5 compile failed, compiler error lines redacted to avoid environment leakage'
    throw 'ForceTickSyncEA failed compile'
  }
  Write-Host 'HFM_FORCE_TICK_EA_COMPILE compiler_errors=0 binary_present=true'
  $iniBody=@"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=HFMarketsGlobal-Demo4
KeepPrivate=0
[Experts]
Enabled=1
AllowLiveTrading=1
AllowDllImport=0
[StartUp]
Expert=ForceTickSyncEA_HFM_2026Q1
Symbol=XAUUSD
Period=M5
"@
  Set-Content -LiteralPath $config -Value $iniBody -Encoding Unicode
  # Startup Expert is attached to the chart; Algo Trading enabled through platform config.
  # EA only uses SymbolSelect and CopyTicksRange. No trading API calls.
  Write-Host 'HFM_FORCE_TICK_EA_CONFIG Expert in MQL5/Experts; AlgoTrading Enabled=1 AllowLiveTrading=1, Demo4 only'
  $proc=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(17)
  $observed=@()
  while((Get-Date) -lt $deadline){
    if(Test-Path -LiteralPath $commonCsv){
      try {
        $observed=@(Import-Csv -LiteralPath $commonCsv -ErrorAction Stop)
        $months=@($observed | Where-Object { $_.month -match '^2026-0[1-3]$' })
        if($months.Count -eq 3){break}
      }catch{Write-Host 'EA status file still being written'}
    }
    if($proc.HasExited){break}
    Start-Sleep -Seconds 5
    $proc.Refresh()
  }
  if(-not (Test-Path -LiteralPath $commonCsv)){throw 'EA did not create common status CSV: EA start not verified'}
  $rows=@(Import-Csv -LiteralPath $commonCsv)
  $boot=@($rows | Where-Object {$_.month -eq 'BOOT'} | Select-Object -Last 1)
  if($boot.Count -ne 1){throw 'EA startup not verified: missing BOOT record'}
  $algoTerminal=([int]$boot[0].head -eq 1)
  $algoEA=([int]$boot[0].tail -eq 1)
  $connectedAtBoot=([int]$boot[0].error -eq 1)
  Write-Host "HFM_FORCE_TICK_EA_RUNTIME connected_at_boot=$connectedAtBoot terminal_algo_allowed=$algoTerminal ea_trade_allowed=$algoEA"
  $monthsOutput=@()
  foreach($month in @('2026-01','2026-02','2026-03')){
    $row=@($rows | Where-Object {$_.month -eq $month} | Select-Object -Last 1)
    if($row.Count -ne 1){
      $monthsOutput+=[ordered]@{month=$month;head_ticks=$null;tail_ticks=$null;error_code=$null;status='NO_MONTH_RESULT'}
      Write-Host "HFM_FORCE_TICK_EA_RESULT month=$month status=NO_MONTH_RESULT"
    }else{
      $q=$row[0]
      $monthsOutput+=[ordered]@{month=$month;head_ticks=[int]$q.head;tail_ticks=[int]$q.tail;first_tick=$q.first;error_code=[int]$q.error;status=$q.status}
      Write-Host "HFM_FORCE_TICK_EA_RESULT month=$month head=$($q.head) tail=$($q.tail) error=$($q.error) status=$($q.status)"
    }
  }
  $allAvailable=(@($monthsOutput | Where-Object {$_.status -eq 'OK'}).Count -eq 3)
  [ordered]@{
    broker='HFM'
    server='HFMarketsGlobal-Demo4'
    symbol='XAUUSD'
    ea_location='MQL5/Experts'
    ea_source='uploaded ForceTickSyncEA with CI-only result/permission telemetry'
    algo_config_enabled=$true
    terminal_algo_allowed_observed=$algoTerminal
    ea_trade_allowed_observed=$algoEA
    connected_at_initialization=$connectedAtBoot
    sends_trading_orders=$false
    requested_period='2026-01-01 through 2026-03-31'
    scope='First and last five days in each month; not full-month tick history certification'
    all_three_months_returned_ticks=$allAvailable
    months=$monthsOutput
  } | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HFM_FORCE_TICK_EA_SUMMARY all_three_months_returned_ticks=$allAvailable"
} finally {
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item -LiteralPath $config -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
