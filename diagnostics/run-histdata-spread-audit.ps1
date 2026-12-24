$ErrorActionPreference='Stop'
$homePath=$env:MT5_HOME
if(-not $homePath -or -not (Test-Path (Join-Path $homePath 'terminal64.exe'))){throw 'MT5_HOME missing'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'Demo credentials missing'}
$terminal=Join-Path $homePath 'terminal64.exe'
$editor=Join-Path $homePath 'metaeditor64.exe'
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\HistData_Spread_Audit.mq5'
$target=Join-Path $homePath 'MQL5\Scripts\HistData_Spread_Audit.mq5'
$binary=[IO.Path]::ChangeExtension($target,'.ex5')
$compilerLog=Join-Path $env:RUNNER_TEMP 'histdata-spread-compile.log'
$cfg=Join-Path $env:RUNNER_TEMP 'histdata-spread-start.ini'
$csv=Join-Path $homePath 'MQL5\Files\histdata-spread-audit.csv'
$output=Join-Path $env:GITHUB_WORKSPACE 'output\histdata-march-spread-audit.json'
$process=$null
New-Item -ItemType Directory -Force (Split-Path $target -Parent),(Split-Path $output -Parent) | Out-Null
Remove-Item -LiteralPath $csv,$compilerLog,$cfg,$binary -Force -ErrorAction SilentlyContinue
try {
  if(-not (Test-Path (Join-Path $homePath 'bases\Custom'))){throw 'Verified HistData custom snapshot not restored'}
  Copy-Item $src $target -Force
  $meta=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$target+'" /log:"'+$compilerLog+'"') -PassThru
  if(-not $meta.WaitForExit(180000)){
    Stop-Process -Id $meta.Id -Force -ErrorAction SilentlyContinue
    throw 'Spread audit MQL5 compile timed out'
  }
  if(-not (Test-Path $binary) -or -not (Test-Path $compilerLog) -or
     (Get-Content -LiteralPath $compilerLog -Raw) -notmatch '(?i)\b0 errors?\b'){
    if(Test-Path $compilerLog){
      $compileText=Get-Content $compilerLog -Raw
      $failureCount=([regex]::Matches($compileText,'(?im)\berror\b')).Count
      Write-Host "HIST_SPREAD_COMPILE_FAILURE logged_error_mentions=$failureCount"
    }
    throw 'Spread audit MQL5 compile failed'
  }
  Write-Host 'HIST_SPREAD_COMPILE compiler_errors=0'
  $ini=@"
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
Script=HistData_Spread_Audit
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
  Set-Content -LiteralPath $cfg -Value $ini -Encoding Unicode
  $process=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$cfg+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(8)
  while((Get-Date) -lt $deadline){
    if(Test-Path $csv){
      try{
        $rows=@(Import-Csv -LiteralPath $csv -ErrorAction Stop)
        if(@($rows|Where-Object {$_.date -eq 'TOTAL'}).Count -eq 1){break}
      }catch{}
    }
    $process.Refresh()
    if($process.HasExited){break}
    Start-Sleep -Seconds 5
  }
  if(-not (Test-Path $csv)){throw 'No HistData spread CSV; source or script unavailable'}
  if(-not $process.WaitForExit(45000)){throw 'MT5 spread audit failed to exit cleanly; custom registry not verified'}
  $rows=@(Import-Csv -LiteralPath $csv)
  if($rows.Count -ne 8){throw "Expected 7 days and total, got $($rows.Count)"}
  $days=@($rows|Where-Object {$_.date -ne 'TOTAL'})
  $total=@($rows|Where-Object {$_.date -eq 'TOTAL'})
  if($total.Count -ne 1){throw 'Missing total spread audit row'}
  if([long]$total[0].ticks -le 0 -or [long]$total[0].session_first_ticks -le 0 -or [long]$total[0].error -ne 0){
    throw 'Invalid data volume or errors in spread summary'
  }
  $daily=@()
  foreach($row in $days){
    $date=[datetime]::ParseExact($row.date,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
    if($date -lt [datetime]'2025-03-03' -or $date -gt [datetime]'2025-03-09'){throw 'Unexpected audit date'}
    if($date.DayOfWeek -notin @('Saturday','Sunday') -and [long]$row.ticks -le 0){throw "Missing weekday ticks on $($row.date)"}
    $daily+= [ordered]@{
      date=$date.ToString('yyyy-MM-dd')
      ticks=[long]$row.ticks
      tick_spread_above_030=[long]$row.tick_spread_above
      m5_first_ticks=[long]$row.m5_first_ticks
      session_m5_first_ticks=[long]$row.session_first_ticks
      session_spread_above_030=[long]$row.session_above
      session_p50_price=[double]::Parse($row.session_p50,[Globalization.CultureInfo]::InvariantCulture)
      session_p90_price=[double]::Parse($row.session_p90,[Globalization.CultureInfo]::InvariantCulture)
      session_p95_price=[double]::Parse($row.session_p95,[Globalization.CultureInfo]::InvariantCulture)
      copyticks_last_error=[int]$row.error
    }
  }
  $t=$total[0]
  $session=[long]$t.session_first_ticks
  $above=[long]$t.session_above
  $summary=[ordered]@{
    version=1
    symbol='XAUUSD_HISTDATA'
    source='Verified 47-month native HistData MT5 custom snapshot'
    audit_window='2025-03-03 through 2025-03-09 inclusive'
    sample_method='First available valid quote tick for each M5 bucket during source timestamp 08:00-20:59 Mon-Fri'
    threshold_price_units=0.30
    total_ticks=[long]$t.ticks
    tick_quotes_valid=[long]$t.valid_quotes
    raw_tick_spread_over_threshold=[long]$t.tick_spread_above
    m5_first_ticks=[long]$t.m5_first_ticks
    session_first_ticks=$session
    session_over_threshold=$above
    session_equal_threshold=[long]$t.session_equal
    session_over_threshold_percent=[math]::Round(100*$above/$session,2)
    session_p50_price=[double]::Parse($t.session_p50,[Globalization.CultureInfo]::InvariantCulture)
    session_p90_price=[double]::Parse($t.session_p90,[Globalization.CultureInfo]::InvariantCulture)
    session_p95_price=[double]::Parse($t.session_p95,[Globalization.CultureInfo]::InvariantCulture)
    session_min_price=[double]::Parse($t.session_min,[Globalization.CultureInfo]::InvariantCulture)
    session_max_price=[double]::Parse($t.session_max,[Globalization.CultureInfo]::InvariantCulture)
    integrity_errors=[long]$t.error
    trading_logic_unchanged=$true
    note='Spread sampled at first tick in 5min bucket, approximating EA new-bar check; other EA filters may change counts.'
    daily=$daily
  }
  $summary|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $output -Encoding UTF8
  Write-Host "HIST_SPREAD_RESULT ticks=$($t.ticks) session_m5=$session spread_over_030=$above pct=$($summary.session_over_threshold_percent) p50=$($summary.session_p50_price) p90=$($summary.session_p90_price) p95=$($summary.session_p95_price)"
  foreach($day in $daily){Write-Host "HIST_SPREAD_DAY date=$($day.date) session_m5=$($day.session_m5_first_ticks) over_030=$($day.session_spread_above_030)"}
}finally{
  if($process -and -not $process.HasExited){Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
