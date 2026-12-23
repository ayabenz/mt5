param(
  [Parameter(Mandatory=$true)][string]$Month,
  [switch]$ExactOctoberDedup
)
$ErrorActionPreference = 'Stop'
if ($Month -notmatch '^202[3-6](0[1-9]|1[0-2])$' -or $Month -gt '202611') { throw 'Month outside HistData archive Jan 2023 to Nov 2026' }
if ($ExactOctoberDedup -and $Month -notin @('202310','202410','202510')) { throw 'Exact dedup restricted to three October replay months' }
if (-not $env:MT5_HOME) { throw 'MT5_HOME missing' }
if ($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)) { throw 'HFM demo secrets missing' }
if ([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)) { throw 'Drive config missing' }
$terminalHome = $env:MT5_HOME
$workspace = $env:GITHUB_WORKSPACE
$rootFolder = '1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$remote = 'hfm-drive:HistData/XAUUSD'
$sourceRemote = "$remote/ticks/$($Month.Substring(0,4))/$Month"
$stateRemote = "$remote/mt5-native-state"
$local = Join-Path $env:RUNNER_TEMP "histdata-$Month"
$manifestFile = Join-Path $local 'source-manifest.json'
$auditFile = Join-Path $local 'source-audit.json'
$sourceZip = Join-Path $local 'source.zip'
$csvGz = Join-Path $local 'ticks.csv.gz'
$utcManifestFile = Join-Path $local 'utc-manifest.json'
$scriptSource = Join-Path $workspace 'src\HistData_Custom_Tick_Importer.mq5'
$scriptTarget = Join-Path $terminalHome 'MQL5\Scripts\HistData_Custom_Tick_Importer.mq5'
$exe = [IO.Path]::ChangeExtension($scriptTarget,'.ex5')
$compilerLog = Join-Path $local 'metaeditor.log'
$ini = Join-Path $local 'terminal.ini'
$jobFile = Join-Path $terminalHome 'MQL5\Files\histdata-import-job.txt'
$csvFile = Join-Path $terminalHome 'MQL5\Files\histdata-import.csv'
$resultFile = Join-Path $terminalHome 'MQL5\Files\histdata-import-result.txt'
$output = Join-Path $workspace "output\histdata-import-$Month.json"
$conf = Join-Path $local 'rclone.conf'
$proc = $null
New-Item -ItemType Directory -Force -Path $local,(Split-Path $scriptTarget -Parent),(Split-Path $jobFile -Parent),(Split-Path $output -Parent) | Out-Null
try {
  [IO.File]::WriteAllBytes($conf,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
  $env:RCLONE_CONFIG = $conf
  $remotes = @(rclone listremotes)
  if ($LASTEXITCODE -ne 0 -or $remotes -notcontains 'hfm-drive:') { throw 'Configured rclone remote missing' }

  # Download original ZIP; do not trust unverified remote filenames or metadata.
  & rclone copyto "$sourceRemote/manifest.json" $manifestFile --drive-root-folder-id $rootFolder --retries 2
  if ($LASTEXITCODE -ne 0) { throw 'HistData monthly source manifest download failed' }
  $srcManifest = Get-Content -LiteralPath $manifestFile -Raw | ConvertFrom-Json
  if ($srcManifest.month -ne $Month -or $srcManifest.sha256 -notmatch '^[a-f0-9]{64}$') { throw 'Invalid HistData source month or hash' }
  & rclone copyto "$sourceRemote/$($srcManifest.sha256).zip" $sourceZip --drive-root-folder-id $rootFolder --retries 2
  if ($LASTEXITCODE -ne 0) { throw 'HistData monthly source ZIP download failed' }
  if ((Get-FileHash -LiteralPath $sourceZip -Algorithm SHA256).Hash.ToLowerInvariant() -cne $srcManifest.sha256) {
    throw 'HistData source ZIP SHA256 mismatch'
  }
  if ($Month -in @('202310','202410','202510') -and -not $ExactOctoberDedup) {
    throw 'Historic October requires explicit byte-exact duplicate-hour validation'
  }
  $normalizerScript=if($ExactOctoberDedup){'scripts\prepare-histdata-october-exact-dedup.py'}else{'scripts\prepare-histdata-mt5-utc.py'}
  $normalizerArgs=@((Join-Path $workspace $normalizerScript), '--zip', $sourceZip, '--manifest', $manifestFile, '--month', $Month, '--output', $csvGz, '--report', $utcManifestFile)
  if ($Month -ge '202606' -and $Month -le '202611') {
    $normalizerArgs+='--allow-bounded-one-second-regressions'
    Write-Host "Applying explicitly audited maximum-1000ms monotonic timestamp correction to $Month (prices and source order unchanged)."
  }
  & python @normalizerArgs
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $utcManifestFile)) { throw 'UTC conversion/one-second chronology guard failed' }
  $utc = Get-Content -LiteralPath $utcManifestFile -Raw | ConvertFrom-Json
  if($Month -ge '202606' -and $Month -le '202611'){
    & rclone copyto "$sourceRemote/audit.json" $auditFile --drive-root-folder-id $rootFolder --retries 2
    if($LASTEXITCODE -ne 0){throw 'Source audit missing'}
    $audit=Get-Content -LiteralPath $auditFile -Raw | ConvertFrom-Json
    if($audit.month -ne $Month -or $audit.source_sha256 -cne $srcManifest.sha256 -or
      [long]$audit.rows -ne [long]$utc.ticks -or
      [long]$audit.timestamp_regressions -ne [long]$utc.raw_adjacent_regressions -or
      [long]$utc.maximum_timestamp_adjustment_ms -gt 1000 -or
      $utc.timestamp_correction_mode -ne 'bounded_1s_monotonic_clamp'){
      throw 'Corrected source does not match original full-row audit'
    }
  }
  if ($utc.source_month -ne $Month -or $utc.output_sha256 -notmatch '^[a-f0-9]{64}
  $read = [IO.File]::OpenRead($csvGz)
  $decompress = [IO.Compression.GzipStream]::new($read,[IO.Compression.CompressionMode]::Decompress)
  try {
    $out = [IO.File]::Create($csvFile)
    try { $decompress.CopyTo($out) } finally { $out.Dispose() }
  } finally { $decompress.Dispose(); $read.Dispose() }
  Copy-Item -LiteralPath $scriptSource -Destination $scriptTarget -Force
  Remove-Item -LiteralPath $exe,$compilerLog,$resultFile -Force -ErrorAction SilentlyContinue
  $editor = Join-Path $terminalHome 'metaeditor64.exe'
  $compile = Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$scriptTarget+'" /log:"'+$compilerLog+'"') -PassThru
  if (-not $compile.WaitForExit(180000)) { Stop-Process -Id $compile.Id -Force -ErrorAction SilentlyContinue; throw 'Importer compile timeout' }
  if (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $compilerLog)) { throw 'Importer executable or compiler log missing' }
  $compilerText = Get-Content -LiteralPath $compilerLog -Raw
  if ($compilerText -notmatch '(?i)\b0 errors?\b') { throw 'MQL5 importer did not compile cleanly' }
  Write-Host 'HistData custom importer compiled (0 errors).'
  $importMode=if($ExactOctoberDedup){"$Month`r`nno_overwrite`r`n"}else{$Month}
  [IO.File]::WriteAllText($jobFile,$importMode,[Text.UTF8Encoding]::new($false))
  $iniText = @"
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
Script=HistData_Custom_Tick_Importer
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
  Set-Content -LiteralPath $ini -Value $iniText -Encoding Unicode
  $terminal = Join-Path $terminalHome 'terminal64.exe'
  $proc = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
  if (-not $proc.WaitForExit(1200000)) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue; throw 'Monthly custom tick import exceeded 20 minutes' }
  if (-not (Test-Path -LiteralPath $resultFile)) { throw 'Importer status file was not produced' }
  $text = (Get-Content -LiteralPath $resultFile -Raw).Trim()
  Write-Host "MQL5 import summary: $text"
  $parts = $text.Split(',')
  if ($parts.Count -ne 5 -or $parts[0] -ne 'SUCCESS' -or $parts[1] -ne $Month) { throw 'MQL5 custom symbol import did not complete successfully' }
  $rows = [long]$parts[2];$added = [long]$parts[3];$verified = [long]$parts[4]
  if ($rows -le 0 -or $rows -ne [long]$utc.ticks -or $added -ne $rows -or $verified -ne $rows) { throw 'Tick count differs between source, importer and readback' }
  [ordered]@{
    status = 'import_verified_on_current_runner'
    symbol = 'XAUUSD_HISTDATA'
    month = $Month
    rows = $rows
    readback_rows = $verified
    source_zip_sha256 = $srcManifest.sha256
    utc_staging_sha256 = $utc.output_sha256
    preserved_to_remote_state = $false
    timezone_assumption = 'HistData published fixed UTC-05; three October replay duplicates retained only once where byte-exact'
    timestamp_correction_mode = $utc.timestamp_correction_mode
    timestamp_corrected_rows = [long]$utc.timestamp_corrected_rows
    maximum_timestamp_adjustment_ms = [long]$utc.maximum_timestamp_adjustment_ms
    source_order_preserved = $true
    source_prices_modified = $false
    exact_duplicate_hour_rows_removed = if($ExactOctoberDedup){[long]$utc.discarded_exact_duplicate_rows}else{0}
    source_equivalent_to_hfm = $false
  } | ConvertTo-Json | Set-Content -LiteralPath $output -Encoding UTF8
  Write-Host "Imported month $Month into XAUUSD_HISTDATA and verified $rows ticks on runner."
} finally {
  if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
  Remove-Item -LiteralPath $csvFile,$jobFile,$resultFile,$ini,$conf,$sourceZip,$csvGz,$compilerLog -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64,Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
) { throw 'UTC staging manifest mismatch' }
  if($ExactOctoberDedup){
    if($utc.status -ne 'verified_exact_duplicate_hour_removed_not_imported' -or
       [long]$utc.discarded_exact_duplicate_rows -le 0 -or
       [long]$utc.source_tick_rows -ne ([long]$utc.ticks+[long]$utc.discarded_exact_duplicate_rows) -or
       $utc.exact_match_fraction -ne 1.0 -or $utc.original_zip_modified -ne $false -or
       $utc.source_order_of_retained_ticks_preserved -ne $true){
      throw 'October byte-exact replay dedup report failed strict validation'
    }
    $stageManifest=Join-Path $local 'october-stage-verified.json'
    & rclone copyto "$remote/mt5-staging-october-exact-dedup/$Month/manifest.json" $stageManifest --drive-root-folder-id $rootFolder --retries 2
    if($LASTEXITCODE -ne 0){throw 'October stage verification manifest unavailable'}
    $stage=Get-Content -LiteralPath $stageManifest -Raw | ConvertFrom-Json
    # gzip output embeds a creation timestamp; compressed SHA256 differs across independent runs.
    # Both independent passes verify original ZIP SHA256 and exact tick/duplicate counts.
    if($stage.source_zip_sha256 -cne $srcManifest.sha256 -or
       [long]$stage.retained_tick_rows -ne [long]$utc.ticks -or
       [long]$stage.discarded_exact_duplicate_rows -ne [long]$utc.discarded_exact_duplicate_rows){
      throw 'Independent Drive staging hash differs from regenerated importer output'
    }
  }
  $read = [IO.File]::OpenRead($csvGz)
  $decompress = [IO.Compression.GzipStream]::new($read,[IO.Compression.CompressionMode]::Decompress)
  try {
    $out = [IO.File]::Create($csvFile)
    try { $decompress.CopyTo($out) } finally { $out.Dispose() }
  } finally { $decompress.Dispose(); $read.Dispose() }
  Copy-Item -LiteralPath $scriptSource -Destination $scriptTarget -Force
  Remove-Item -LiteralPath $exe,$compilerLog,$resultFile -Force -ErrorAction SilentlyContinue
  $editor = Join-Path $terminalHome 'metaeditor64.exe'
  $compile = Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$scriptTarget+'" /log:"'+$compilerLog+'"') -PassThru
  if (-not $compile.WaitForExit(180000)) { Stop-Process -Id $compile.Id -Force -ErrorAction SilentlyContinue; throw 'Importer compile timeout' }
  if (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $compilerLog)) { throw 'Importer executable or compiler log missing' }
  $compilerText = Get-Content -LiteralPath $compilerLog -Raw
  if ($compilerText -notmatch '(?i)\b0 errors?\b') { throw 'MQL5 importer did not compile cleanly' }
  Write-Host 'HistData custom importer compiled (0 errors).'
  [IO.File]::WriteAllText($jobFile,$Month,[Text.UTF8Encoding]::new($false))
  $iniText = @"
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
Script=HistData_Custom_Tick_Importer
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
  Set-Content -LiteralPath $ini -Value $iniText -Encoding Unicode
  $terminal = Join-Path $terminalHome 'terminal64.exe'
  $proc = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
  if (-not $proc.WaitForExit(1200000)) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue; throw 'Monthly custom tick import exceeded 20 minutes' }
  if (-not (Test-Path -LiteralPath $resultFile)) { throw 'Importer status file was not produced' }
  $text = (Get-Content -LiteralPath $resultFile -Raw).Trim()
  Write-Host "MQL5 import summary: $text"
  $parts = $text.Split(',')
  if ($parts.Count -ne 5 -or $parts[0] -ne 'SUCCESS' -or $parts[1] -ne $Month) { throw 'MQL5 custom symbol import did not complete successfully' }
  $rows = [long]$parts[2];$added = [long]$parts[3];$verified = [long]$parts[4]
  if ($rows -le 0 -or $rows -ne [long]$utc.ticks -or $added -ne $rows -or $verified -ne $rows) { throw 'Tick count differs between source, importer and readback' }
  [ordered]@{
    status = 'import_verified_on_current_runner'
    symbol = 'XAUUSD_HISTDATA'
    month = $Month
    rows = $rows
    readback_rows = $verified
    source_zip_sha256 = $srcManifest.sha256
    utc_staging_sha256 = $utc.output_sha256
    preserved_to_remote_state = $false
    timezone_assumption = 'HistData published fixed UTC-05; October 2023-2025 excluded'
    timestamp_correction_mode = $utc.timestamp_correction_mode
    timestamp_corrected_rows = [long]$utc.timestamp_corrected_rows
    maximum_timestamp_adjustment_ms = [long]$utc.maximum_timestamp_adjustment_ms
    source_order_preserved = $true
    source_prices_modified = $false
    source_equivalent_to_hfm = $false
  } | ConvertTo-Json | Set-Content -LiteralPath $output -Encoding UTF8
  Write-Host "Imported month $Month into XAUUSD_HISTDATA and verified $rows ticks on runner."
} finally {
  if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
  Remove-Item -LiteralPath $csvFile,$jobFile,$resultFile,$ini,$conf,$sourceZip,$csvGz,$compilerLog -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64,Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
