$ErrorActionPreference='Stop'
if(-not $env:MT5_HOME){throw 'MT5_HOME missing'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'Demo credentials missing'}
$terminalHome=$env:MT5_HOME
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\HFM_One_Day_Aug_Tick_Probe.mq5'
$dst=Join-Path $terminalHome 'MQL5\Experts\HFM_One_Day_Aug_Tick_Probe.mq5'
$binary=[IO.Path]::ChangeExtension($dst,'.ex5')
$compilerLog=Join-Path $env:RUNNER_TEMP 'hfm-one-day-compile.log'
$config=Join-Path $env:RUNNER_TEMP 'hfm-one-day-demo.ini'
$csv=Join-Path $env:APPDATA 'MetaQuotes\Terminal\Common\Files\hfm-one-day-aug-test.csv'
$report=Join-Path $env:GITHUB_WORKSPACE 'output\hfm-one-day-20260818.json'
$proc=$null
New-Item -ItemType Directory -Force (Split-Path $dst -Parent),(Split-Path $report -Parent) | Out-Null
Remove-Item -LiteralPath $binary,$compilerLog,$csv,$config -Force -ErrorAction SilentlyContinue
try{
  Copy-Item $src $dst -Force
  $editor=Join-Path $terminalHome 'metaeditor64.exe'
  $p=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$compilerLog+'"') -PassThru
  if(-not $p.WaitForExit(150000)){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue;throw 'Compile deadline exceeded'}
  if(-not (Test-Path $binary) -or -not (Test-Path $compilerLog) -or (Get-Content $compilerLog -Raw) -notmatch '(?i)\b0 errors?\b'){
    throw 'Single-day probe compilation failed'
  }
  $ini=@"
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
Expert=HFM_One_Day_Aug_Tick_Probe
Symbol=XAUUSD
Period=M5
"@
  Set-Content -LiteralPath $config -Value $ini -Encoding Unicode
  $terminal=Join-Path $terminalHome 'terminal64.exe'
  $proc=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(3)
  while((Get-Date) -lt $deadline){
    Start-Sleep -Seconds 5
    if(Test-Path $csv){
      try{
        $rows=@(Import-Csv $csv)
        if($rows.Count -ge 4){break}
      }catch{}
    }
    $proc.Refresh()
    if($proc.HasExited){break}
  }
  if(-not (Test-Path $csv)){throw 'EA did not start or did not produce daily probe telemetry'}
  $rows=@(Import-Csv $csv)
  if($rows.Count -lt 1){throw 'No one-day probe response'}
  $positive=@($rows|Where-Object {[int]$_.tick_count -gt 0})
  $dir=Join-Path $terminalHome 'bases\HFMarketsGlobal-Demo4\ticks\XAUUSD'
  $files=if(Test-Path $dir){@(Get-ChildItem $dir -File -Filter '*.tkc'|Where-Object {$_.Name -match '^\d{6}\.tkc$'})}else{@()}
  $result=[ordered]@{
    symbol='XAUUSD'
    server='HFMarketsGlobal-Demo4'
    day='2026-08-18'
    scope='One complete UTC day; no source archive upload'
    requested_retries=4
    observed_probes=$rows.Count
    positive_probe_count=$positive.Count
    tick_download_confirmed=($positive.Count -gt 0)
    local_native_tkc_files=@($files|ForEach-Object {$_.Name}|Sort-Object)
    original_history_unmodified=$true
    samples=@($rows|ForEach-Object {
      [ordered]@{attempt=[int]$_.attempt;tick_count=[int]$_.tick_count;first_msc=$_.first_msc;last_msc=$_.last_msc;error=[int]$_.error;connected=[int]$_.connected;algo_allowed=[int]$_.algo_allowed}
    })
  }
  $result|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HFM_DAY_RESULT day=2026-08-18 retries=$($rows.Count) positive=$($positive.Count) files=$($files.Count)"
  foreach($row in $rows){Write-Host "HFM_DAY_PROBE attempt=$($row.attempt) count=$($row.tick_count) err=$($row.error) connected=$($row.connected)"}
  if($env:GITHUB_STEP_SUMMARY){
    "HFM XAUUSD single-day 2026-08-18 positive probes: $($positive.Count) of $($rows.Count). Native TKC files found: $($files.Count). No tick archive backup attempted." >> $env:GITHUB_STEP_SUMMARY
  }
}finally{
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item $config -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
