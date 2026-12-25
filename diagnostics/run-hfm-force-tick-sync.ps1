$ErrorActionPreference='Stop'
if(-not $env:MT5_HOME){throw 'MT5_HOME not initialized'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){
  throw 'HFM Demo4 credentials are unavailable in environment secrets'
}
$terminalHome=$env:MT5_HOME
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\ForceTickSync_HFM_2026Q1.mq5'
$target=Join-Path $terminalHome 'MQL5\Scripts\ForceTickSync_HFM_2026Q1.mq5'
$binary=[IO.Path]::ChangeExtension($target,'.ex5')
$compilerLog=Join-Path $env:RUNNER_TEMP 'force-tick-sync-compile.log'
$config=Join-Path $env:RUNNER_TEMP 'force-tick-sync-demo.ini'
$csv=Join-Path $terminalHome 'MQL5\Files\force-tick-sync-result.csv'
$report=Join-Path $env:GITHUB_WORKSPACE 'output\hfm-force-tick-sync-2026q1.json'
$terminal=Join-Path $terminalHome 'terminal64.exe'
$proc=$null
New-Item -ItemType Directory -Force (Split-Path $target -Parent),(Split-Path $report -Parent) | Out-Null
Remove-Item -LiteralPath $binary,$compilerLog,$csv,$config -Force -ErrorAction SilentlyContinue
try{
  Copy-Item $src $target -Force
  $editor=Join-Path $terminalHome 'metaeditor64.exe'
  $p=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$target+'" /log:"'+$compilerLog+'"') -PassThru
  if(-not $p.WaitForExit(180000)){
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    throw 'User ForceTickSync script compile timed out'
  }
  if(-not (Test-Path $compilerLog) -or -not (Test-Path $binary)){
    throw 'Compiler output EX5 or log missing'
  }
  $text=Get-Content -LiteralPath $compilerLog -Raw
  if($text -notmatch '(?i)\b0 errors?\b'){throw 'ForceTickSync script did not compile with 0 errors'}
  Write-Host 'ForceTickSync script compiled successfully: 0 errors.'
  $configBody=@"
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
Script=ForceTickSync_HFM_2026Q1
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
  Set-Content -LiteralPath $config -Value $configBody -Encoding Unicode
  $proc=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
  if(-not $proc.WaitForExit(1500000)){
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    throw 'HFM tick probe exceeded 25-minute deadline'
  }
  if(-not (Test-Path $csv)){throw 'MT5 did not produce tick-sync result CSV: startup script or broker connection failed'}
  $rows=@(Import-Csv -LiteralPath $csv)
  if($rows.Count -ne 3){throw "Expected results for Jan, Feb, Mar 2026, got $($rows.Count)"}
  $expected=@('2026-01','2026-02','2026-03')
  $outputRows=@()
  for($i=0;$i -lt 3;$i++){
    $r=$rows[$i]
    if($r.month -ne $expected[$i]){throw 'Returned month mismatch'}
    $outputRows+= [ordered]@{
      month=$r.month
      head_ticks=[long]$r.head_ticks
      tail_ticks=[long]$r.tail_ticks
      first_tick=$r.head_first
      last_tick=$r.tail_last
      head_mt5_error=[int]$r.head_error
      tail_mt5_error=[int]$r.tail_error
      status=$r.status
    }
    Write-Host "HFM_FORCE_TICK_RESULT month=$($r.month) head=$($r.head_ticks) tail=$($r.tail_ticks) first=$($r.head_first) last=$($r.tail_last) status=$($r.status)"
  }
  $allReturned=@($outputRows | Where-Object {$_.status -eq 'BOTH_PROBES_HAVE_TICKS'}).Count -eq 3
  [ordered]@{
    broker='HFM'
    demo_server='HFMarketsGlobal-Demo4'
    symbol='XAUUSD'
    requested_start='2026-01-01'
    requested_end_exclusive='2026-04-01'
    data_source='CopyTicksRange() from HFM MT5'
    coverage_test='5-day beginning and 5-day end probe per month; not full monthly tick completeness test'
    full_month_completeness_verified=$false
    all_three_months_returned_both_probes=$allReturned
    months=$outputRows
  } | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HFM_FORCE_TICK_SUMMARY all_three_months_returned_both_probes=$allReturned"
  if($env:GITHUB_STEP_SUMMARY){
    '### HFM Demo XAUUSD CopyTicksRange broker tick availability, Jan-Mar 2026' >> $env:GITHUB_STEP_SUMMARY
    foreach($r in $outputRows){
      "- $($r.month): first 5 days $($r.head_ticks) ticks, last 5 days $($r.tail_ticks) ticks, status $($r.status)" >> $env:GITHUB_STEP_SUMMARY
    }
    'This is a broker tick availability probe, not proof of complete month-by-month tick history.' >> $env:GITHUB_STEP_SUMMARY
  }
  # A negative result is evidence, not a CI infrastructure failure. Report it in JSON.
}finally{
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item -LiteralPath $config -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
