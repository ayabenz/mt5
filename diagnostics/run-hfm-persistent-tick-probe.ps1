param([int]$Minutes=9)
$ErrorActionPreference='Stop'
if(-not $env:MT5_HOME){throw 'MT5_HOME missing'}
if($Minutes -lt 2 -or $Minutes -gt 260){throw 'Unsafe synchronization runtime'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'HFM demo secrets missing'}
$terminalHome=$env:MT5_HOME
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\HFM_Persistent_Tick_Probe.mq5'
$dst=Join-Path $terminalHome 'MQL5\Experts\HFM_Persistent_Tick_Probe.mq5'
$binary=[IO.Path]::ChangeExtension($dst,'.ex5')
$log=Join-Path $env:RUNNER_TEMP 'hfm-persistent-compiler.log'
$config=Join-Path $env:RUNNER_TEMP 'hfm-persistent-ticks.ini'
$csv=Join-Path $env:APPDATA 'MetaQuotes\Terminal\Common\Files\hfm-persistent-tick-probe.csv'
$report=Join-Path $env:GITHUB_WORKSPACE 'output\hfm-persistent-probe.json'
$terminal=Join-Path $terminalHome 'terminal64.exe'
$proc=$null
New-Item -ItemType Directory -Path (Split-Path -Parent $dst),(Split-Path -Parent $report) -Force | Out-Null
Remove-Item -LiteralPath $binary,$log,$csv,$config -Force -ErrorAction SilentlyContinue
try {
  Copy-Item -LiteralPath $src -Destination $dst -Force
  $editor=Join-Path $terminalHome 'metaeditor64.exe'
  $p=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$log+'"') -PassThru
  if(-not $p.WaitForExit(180000)){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue;throw 'Persistent EA compile timed out'}
  if(-not (Test-Path $log) -or -not (Test-Path $binary)){throw 'Persistent EA compiler output missing'}
  if((Get-Content -LiteralPath $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Persistent tick probe compile errors'}
  Write-Host 'HFM_PERSISTENT: compile succeeded with 0 errors.'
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
Expert=HFM_Persistent_Tick_Probe
Symbol=XAUUSD
Period=M5
"@
  Set-Content -LiteralPath $config -Value $ini -Encoding Unicode
  $proc=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
  $deadline=(Get-Date).AddMinutes($Minutes)
  $lastSeen=0
  while((Get-Date) -lt $deadline){
    Start-Sleep -Seconds 15
    $proc.Refresh()
    if($proc.HasExited){Write-Host 'HFM_PERSISTENT: terminal exited unexpectedly';break}
    if(Test-Path $csv){
      try {
        $rows=@(Import-Csv -LiteralPath $csv -ErrorAction Stop)
        $events=@($rows|Where-Object {$_.event -eq 'PROBE'})
        if($events.Count -gt $lastSeen){
          $last=$events[-1]
          Write-Host "HFM_PERSISTENT_PROGRESS probes=$($events.Count) day=$($last.target_date) count=$($last.tick_count) err=$($last.error)"
          $lastSeen=$events.Count
        }
      }catch{}
    }
  }
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  if(-not (Test-Path -LiteralPath $csv)){throw 'No EA startup telemetry: cannot claim terminal synchronization'}
  $all=@(Import-Csv -LiteralPath $csv)
  $boot=@($all|Where-Object {$_.event -eq 'BOOT'})
  $probes=@($all|Where-Object {$_.event -eq 'PROBE'})
  if($boot.Count -ne 1){throw 'EA BOOT event was not observed'}
  $successful=@($probes|Where-Object {[long]$_.tick_count -gt 0})
  $oldest=$null
  if($successful.Count -gt 0){$oldest=($successful|Sort-Object target_date|Select-Object -First 1).target_date}
  $terminalDataPath=$boot[0].data_path
  $pathMatches=($terminalDataPath -ieq $terminalHome)
  Write-Host "HFM_PERSISTENT: terminal_data_path_matches_portable_home=$pathMatches"
  $tickDir=Join-Path $terminalHome 'bases\HFMarketsGlobal-Demo4\ticks\XAUUSD'
  $archives=if(Test-Path $tickDir){@(Get-ChildItem $tickDir -File -Filter '*.tkc'|Where-Object {$_.Name -match '^\d{6}\.tkc$'})}else{@()}
  Write-Host "HFM_PERSISTENT_SUMMARY probes=$($probes.Count) positive=$($successful.Count) oldest=$oldest tkc_files=$($archives.Count)"
  [ordered]@{
    source='HFM Demo4'
    symbol='XAUUSD'
    algo_trading_requested=$true
    ea_boot_logged=$true
    connected_at_boot=([int]$boot[0].connected -eq 1)
    algo_allowed_at_boot=([int]$boot[0].algo_allowed -eq 1)
    portable_data_path_confirmed=$pathMatches
    probe_rows=$probes.Count
    positive_probe_rows=$successful.Count
    oldest_positive_day=$oldest
    local_tkc_archive_count=$archives.Count
    archive_months=@($archives|ForEach-Object {$_.BaseName}|Sort-Object)
    probe_results=@($probes|Select-Object -Last 30|ForEach-Object {
      [ordered]@{date=$_.target_date;count=[int]$_.tick_count;error=[int]$_.error}
    })
  }|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $report -Encoding UTF8
  if(-not $pathMatches){throw 'Actual MT5 data path differed from expected portable path; cannot safely back up native archives'}
}finally{
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item -LiteralPath $config -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
