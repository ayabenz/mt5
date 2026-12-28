param([Parameter(Mandatory=$true)][string]$Month)
$ErrorActionPreference = 'Stop'
if ($Month -notmatch '^202[56](0[1-9]|1[0-2])if (-not $env:MT5_HOME) { throw 'MT5_HOME missing' }
if ($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)) { throw 'HFM demo secrets missing' }
if ([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)) { throw 'Drive config missing' }
$terminalHome = $env:MT5_HOME
$workspace = $env:GITHUB_WORKSPACE
$rootFolder = '1DZd9i8gP3RvG0b5nIH9Fdtkint3n0G6d'
$remote = 'hfm-drive:'
$sourceRemote = "$remote/ticks/$($Month.Substring(0,4))/$Month"
$stateRemote = "$remote/mt5-native-state"
$local = Join-Path $env:RUNNER_TEMP "exness-$Month"
$manifestFile = Join-Path $local 'source-manifest.json'
$auditFile = Join-Path $local 'source-audit.json'
$sourceZip = Join-Path $local 'source.zip'
$csvGz = Join-Path $local 'ticks.csv.gz'
$utcManifestFile = Join-Path $local 'utc-manifest.json'
$scriptSource = Join-Path $workspace 'src\Exness_Custom_Tick_Importer.mq5'
$scriptTarget = Join-Path $terminalHome 'MQL5\Scripts\Exness_Custom_Tick_Importer.mq5'
$exe = [IO.Path]::ChangeExtension($scriptTarget,'.ex5')
$compilerLog = Join-Path $local 'metaeditor.log'
$ini = Join-Path $local 'terminal.ini'
$jobFile = Join-Path $terminalHome 'MQL5\Files\exness-import-job.txt'
$csvFile = Join-Path $terminalHome 'MQL5\Files\exness-import.csv'
$resultFile = Join-Path $terminalHome 'MQL5\Files\exness-import-result.txt'
$output = Join-Path $workspace "output\exness-import-$Month.json"
$conf = Join-Path $local 'rclone.conf'
$proc = $null
New-Item -ItemType Directory -Force -Path $local,(Split-Path $scriptTarget -Parent),(Split-Path $jobFile -Parent),(Split-Path $output -Parent) | Out-Null
try {
  [IO.File]::WriteAllBytes($conf,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
  $env:RCLONE_CONFIG = $conf
  $remotes = @(rclone listremotes)
  if ($LASTEXITCODE -ne 0 -or $remotes -notcontains 'hfm-drive:') { throw 'Configured rclone remote missing' }

  $archiveName=if($Month.StartsWith('2025')){'Exness_XAUUSDm_2025.zip'}elseif($Month -eq '202612'){'Exness_XAUUSDm_2026_12_28.zip'}else{"Exness_XAUUSDm_2026_$($Month.Substring(4,2)).zip"}
  & rclone copyto "$remote$archiveName" $sourceZip --drive-root-folder-id $rootFolder --retries 2
  if($LASTEXITCODE -ne 0){throw 'Exness source download failed'}
  & python (Join-Path $workspace 'scripts/prepare-exness-mt5-utc.py') --zip $sourceZip --output $csvFile --report $utcManifestFile --month $Month
  if($LASTEXITCODE -ne 0){throw 'Exness normalization failed'}
  $utc=Get-Content $utcManifestFile -Raw|ConvertFrom-Json
  if($utc.price_decimal_places -gt 3){throw 'Price precision requires explicit symbol specification verification'}
  Copy-Item -LiteralPath $scriptSource -Destination $scriptTarget -Force
  Remove-Item -LiteralPath $exe,$compilerLog,$resultFile -Force -ErrorAction SilentlyContinue
  $editor = Join-Path $terminalHome 'metaeditor64.exe'
  $compile = Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$scriptTarget+'" /log:"'+$compilerLog+'"') -PassThru
  if (-not $compile.WaitForExit(180000)) { Stop-Process -Id $compile.Id -Force -ErrorAction SilentlyContinue; throw 'Importer compile timeout' }
  if (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $compilerLog)) { throw 'Importer executable or compiler log missing' }
  $compilerText = Get-Content -LiteralPath $compilerLog -Raw
  if ($compilerText -notmatch '(?i)\b0 errors?\b') { throw 'MQL5 importer did not compile cleanly' }
  Write-Host 'Exness custom importer compiled (0 errors).'
  $importJob=$Month
  [IO.File]::WriteAllText($jobFile,$importJob,[Text.UTF8Encoding]::new($false))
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
Script=Exness_Custom_Tick_Importer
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
    symbol = 'XAUUSD_EXNESS'
    month = $Month
    rows = $rows
    readback_rows = $verified
    source_zip_sha256 = $utc.source_sha256
    first_utc = $utc.first_utc
    last_utc = $utc.last_utc
    source_equivalent_to_hfm = $false
  } | ConvertTo-Json | Set-Content -LiteralPath $output -Encoding UTF8
  Write-Host "Imported month $Month into XAUUSD_EXNESS and verified $rows ticks on runner."
} finally {
  if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
  Remove-Item -LiteralPath $csvFile,$jobFile,$resultFile,$ini,$conf,$sourceZip,$csvGz,$compilerLog -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64,Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
) { throw 'Invalid Exness month' }
if (-not $env:MT5_HOME) { throw 'MT5_HOME missing' }
if ($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)) { throw 'HFM demo secrets missing' }
if ([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)) { throw 'Drive config missing' }
$terminalHome = $env:MT5_HOME
$workspace = $env:GITHUB_WORKSPACE
$rootFolder = '1DZd9i8gP3RvG0b5nIH9Fdtkint3n0G6d'
$remote = 'hfm-drive:Exness/XAUUSD'
$sourceRemote = "$remote/ticks/$($Month.Substring(0,4))/$Month"
$stateRemote = "$remote/mt5-native-state"
$local = Join-Path $env:RUNNER_TEMP "exness-$Month"
$manifestFile = Join-Path $local 'source-manifest.json'
$auditFile = Join-Path $local 'source-audit.json'
$sourceZip = Join-Path $local 'source.zip'
$csvGz = Join-Path $local 'ticks.csv.gz'
$utcManifestFile = Join-Path $local 'utc-manifest.json'
$scriptSource = Join-Path $workspace 'src\Exness_Custom_Tick_Importer.mq5'
$scriptTarget = Join-Path $terminalHome 'MQL5\Scripts\Exness_Custom_Tick_Importer.mq5'
$exe = [IO.Path]::ChangeExtension($scriptTarget,'.ex5')
$compilerLog = Join-Path $local 'metaeditor.log'
$ini = Join-Path $local 'terminal.ini'
$jobFile = Join-Path $terminalHome 'MQL5\Files\exness-import-job.txt'
$csvFile = Join-Path $terminalHome 'MQL5\Files\exness-import.csv'
$resultFile = Join-Path $terminalHome 'MQL5\Files\exness-import-result.txt'
$output = Join-Path $workspace "output\exness-import-$Month.json"
$conf = Join-Path $local 'rclone.conf'
$proc = $null
New-Item -ItemType Directory -Force -Path $local,(Split-Path $scriptTarget -Parent),(Split-Path $jobFile -Parent),(Split-Path $output -Parent) | Out-Null
try {
  [IO.File]::WriteAllBytes($conf,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
  $env:RCLONE_CONFIG = $conf
  $remotes = @(rclone listremotes)
  if ($LASTEXITCODE -ne 0 -or $remotes -notcontains 'hfm-drive:') { throw 'Configured rclone remote missing' }

  $archiveName=if($Month.StartsWith('2025')){'Exness_XAUUSDm_2025.zip'}elseif($Month -eq '202612'){'Exness_XAUUSDm_2026_12_28.zip'}else{"Exness_XAUUSDm_2026_$($Month.Substring(4,2)).zip"}
  & rclone copyto "$remote/$archiveName" $sourceZip --drive-root-folder-id $rootFolder --retries 2
  if($LASTEXITCODE -ne 0){throw 'Exness source download failed'}
  & python (Join-Path $workspace 'scripts/prepare-exness-mt5-utc.py') --zip $sourceZip --output $csvFile --report $utcManifestFile --month $Month
  if($LASTEXITCODE -ne 0){throw 'Exness normalization failed'}
  $utc=Get-Content $utcManifestFile -Raw|ConvertFrom-Json
  if($utc.price_decimal_places -gt 3){throw 'Price precision requires explicit symbol specification verification'}
  Copy-Item -LiteralPath $scriptSource -Destination $scriptTarget -Force
  Remove-Item -LiteralPath $exe,$compilerLog,$resultFile -Force -ErrorAction SilentlyContinue
  $editor = Join-Path $terminalHome 'metaeditor64.exe'
  $compile = Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$scriptTarget+'" /log:"'+$compilerLog+'"') -PassThru
  if (-not $compile.WaitForExit(180000)) { Stop-Process -Id $compile.Id -Force -ErrorAction SilentlyContinue; throw 'Importer compile timeout' }
  if (-not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $compilerLog)) { throw 'Importer executable or compiler log missing' }
  $compilerText = Get-Content -LiteralPath $compilerLog -Raw
  if ($compilerText -notmatch '(?i)\b0 errors?\b') { throw 'MQL5 importer did not compile cleanly' }
  Write-Host 'Exness custom importer compiled (0 errors).'
  $importJob=if($ExactOctoberDedup){"$Month`r`nno_overwrite`r`n"}else{$Month}
  [IO.File]::WriteAllText($jobFile,$importJob,[Text.UTF8Encoding]::new($false))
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
Script=Exness_Custom_Tick_Importer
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
    symbol = 'XAUUSD_EXNESS'
    month = $Month
    rows = $rows
    readback_rows = $verified
    source_zip_sha256 = $srcManifest.sha256
    utc_staging_sha256 = $utc.output_sha256
    preserved_to_remote_state = $false
    timezone_assumption = 'Exness published fixed UTC-05; October 2023-2025 excluded'
    timestamp_correction_mode = $utc.timestamp_correction_mode
    timestamp_corrected_rows = [long]$utc.timestamp_corrected_rows
    maximum_timestamp_adjustment_ms = [long]$utc.maximum_timestamp_adjustment_ms
    source_order_preserved = $true
    source_prices_modified = $false
    exact_duplicate_hour_rows_removed = if($ExactOctoberDedup){[long]$utc.discarded_exact_duplicate_rows}else{0}
    source_equivalent_to_hfm = $false
  } | ConvertTo-Json | Set-Content -LiteralPath $output -Encoding UTF8
  Write-Host "Imported month $Month into XAUUSD_EXNESS and verified $rows ticks on runner."
} finally {
  if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
  Remove-Item -LiteralPath $csvFile,$jobFile,$resultFile,$ini,$conf,$sourceZip,$csvGz,$compilerLog -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64,Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
