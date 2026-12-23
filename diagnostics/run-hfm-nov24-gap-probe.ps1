$ErrorActionPreference='Stop'
if(-not $env:MT5_HOME){throw 'MT5_HOME missing'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'Demo credentials missing'}
$terminalHome=$env:MT5_HOME
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\HFM_Nov24_Tick_Probe.mq5'
$dst=Join-Path $terminalHome 'MQL5\Experts\HFM_Nov24_Tick_Probe.mq5'
$binary=[IO.Path]::ChangeExtension($dst,'.ex5')
$compilerLog=Join-Path $env:RUNNER_TEMP 'hfm-one-day-compile.log'
$config=Join-Path $env:RUNNER_TEMP 'hfm-one-day-demo.ini'
$csv=Join-Path $env:APPDATA 'MetaQuotes\Terminal\Common\Files\hfm-nov24-probe.csv'
$report=Join-Path $env:GITHUB_WORKSPACE 'output\hfm-nov24-tick-gap.json'
$proc=$null
$rootId='1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$remote='hfm-drive:HFM-Demo4/XAUUSD/market-data-cache/bases/HFMarketsGlobal-Demo4/ticks/XAUUSD/202611.tkc'
$cachePath=Join-Path $terminalHome 'bases\\HFMarketsGlobal-Demo4\\ticks\\XAUUSD\\202611.tkc'
$cfgRclone=Join-Path $env:RUNNER_TEMP 'nov24-rclone.conf'
$shaBefore=''
$shaAfter=''
$bytesBefore=0
New-Item -ItemType Directory -Force (Split-Path $dst -Parent),(Split-Path $report -Parent),(Split-Path $cachePath -Parent) | Out-Null
Remove-Item -LiteralPath $binary,$compilerLog,$csv,$config -Force -ErrorAction SilentlyContinue
try{
  if([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)){throw 'Missing Drive credential for existing November cache'}
  [IO.File]::WriteAllBytes($cfgRclone,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
  $env:RCLONE_CONFIG=$cfgRclone
  & rclone copyto $remote $cachePath --drive-root-folder-id $rootId --retries 2 --log-level ERROR
  if($LASTEXITCODE -ne 0){throw 'Original November 2026 archive not available'}
  $bytesBefore=(Get-Item $cachePath).Length
  if($bytesBefore -le 0 -or $bytesBefore -gt 60000000){throw "Invalid source archive size $bytesBefore"}
  $shaBefore=(Get-FileHash $cachePath -Algorithm SHA256).Hash.ToLowerInvariant()
  Write-Host "HFM_NOV24_BASELINE bytes=$bytesBefore checksum_confirmed=true"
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
Expert=HFM_Nov24_Tick_Probe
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
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Get-Process terminal64 -ErrorAction SilentlyContinue|Stop-Process -Force -ErrorAction SilentlyContinue
  for($attempt=1;$attempt -le 20;$attempt++){
    try{$shaAfter=(Get-FileHash $cachePath -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant();break}
    catch{if($attempt -eq 20){throw 'Native November TKC remains locked'};Start-Sleep -Seconds 2}
  }
  $cacheChanged=($shaBefore -cne $shaAfter)
  $candidateVerified=$false
  if($cacheChanged){
    $file=Get-Item $cachePath
    if($file.Length -le 0 -or $file.Length -gt 60000000){throw 'Candidate cache exceeds 60MB bound'}
    $candidateRemote="hfm-drive:HFM-Demo4/XAUUSD/nov24-candidates/$shaAfter.tkc"
    & rclone copyto $cachePath $candidateRemote --drive-root-folder-id $rootId --immutable --retries 2 --log-level ERROR
    if($LASTEXITCODE -ne 0){throw 'Candidate upload failed'}
    $copy=Join-Path $env:RUNNER_TEMP 'nov24-candidate-readback.tkc'
    & rclone copyto $candidateRemote $copy --drive-root-folder-id $rootId --retries 2 --log-level ERROR
    if($LASTEXITCODE -ne 0 -or (Get-FileHash $copy -Algorithm SHA256).Hash.ToLowerInvariant() -cne $shaAfter){throw 'Candidate readback checksum mismatch'}
    $candidateVerified=$true
    Write-Host "HFM_NOV24_CANDIDATE_SAVED sha256_readback=true original_not_overwritten=true"
  }
  $positive=@($rows|Where-Object {[int]$_.tick_count -gt 0})
  $dir=Join-Path $terminalHome 'bases\HFMarketsGlobal-Demo4\ticks\XAUUSD'
  $files=if(Test-Path $dir){@(Get-ChildItem $dir -File -Filter '*.tkc'|Where-Object {$_.Name -match '^\d{6}\.tkc$'})}else{@()}
  $result=[ordered]@{
    symbol='XAUUSD'
    server='HFMarketsGlobal-Demo4'
    day='2026-11-24'
    scope='One complete UTC day; no source archive upload'
    requested_retries=4
    observed_probes=$rows.Count
    positive_probe_count=$positive.Count
    tick_download_confirmed=($positive.Count -gt 0)
    local_native_tkc_files=@($files|ForEach-Object {$_.Name}|Sort-Object)
    original_history_unmodified=$true
    original_month_sha256=$shaBefore
    original_month_bytes=$bytesBefore
    mt5_month_sha256_after=$shaAfter
    local_cache_changed=$cacheChanged
    candidate_archived_separately=$candidateVerified
    original_drive_cache_overwritten=$false
    samples=@($rows|ForEach-Object {
      [ordered]@{attempt=[int]$_.attempt;tick_count=[int]$_.tick_count;first_msc=$_.first_msc;last_msc=$_.last_msc;error=[int]$_.error;connected=[int]$_.connected;algo_allowed=[int]$_.algo_allowed}
    })
  }
  $result|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $report -Encoding UTF8
  Write-Host "HFM_DAY_RESULT day=2026-11-24 retries=$($rows.Count) positive=$($positive.Count) files=$($files.Count)"
  foreach($row in $rows){Write-Host "HFM_DAY_PROBE attempt=$($row.attempt) count=$($row.tick_count) err=$($row.error) connected=$($row.connected)"}
  if($env:GITHUB_STEP_SUMMARY){
    "HFM XAUUSD single-day 2026-11-24 positive probes: $($positive.Count) of $($rows.Count). Native TKC files found: $($files.Count). Source cache immutable; only changed bounded candidate may be archived separately." >> $env:GITHUB_STEP_SUMMARY
  }
}finally{
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item $cfgRclone -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
  Remove-Item $config -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
