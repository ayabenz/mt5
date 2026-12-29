param(
  [Parameter(Mandatory=$true)][ValidateSet('restore','snapshot')][string]$Mode,
  [string]$Month = '',
  [switch]$Backfill
)
$ErrorActionPreference='Stop'
if (-not $env:MT5_HOME) { throw 'MT5_HOME is missing' }
if (-not $env:RCLONE_CONFIG_B64) { throw 'RCLONE_CONFIG_B64 is missing' }
$driveId='1DZd9i8gP3RvG0b5nIH9Fdtkint3n0G6d'
$remote='hfm-drive:mt5-native-state'
$root=Join-Path $env:MT5_HOME 'bases'
$custom=Join-Path $root 'Custom'
$work=Join-Path $env:RUNNER_TEMP 'exness-state'
New-Item -ItemType Directory -Force -Path $work | Out-Null
$cfg=Join-Path $work 'rclone.conf'
$metaFile=Join-Path $work 'state.json'
$manifest=Join-Path $work 'next-state.json'
$remoteMeta="$remote/state.json"
$remoteZipA="$remote/state-slot-a.zip"
$remoteZipB="$remote/state-slot-b.zip"
$zip=Join-Path $work 'custom-state.zip'
$check=Join-Path $work 'verified-download.zip'
try {
  [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
  $env:RCLONE_CONFIG=$cfg
  $existing=$false
  & rclone copyto $remoteMeta $metaFile --drive-root-folder-id $driveId --retries 1 --low-level-retries 1 --log-level CRITICAL 2>$null
  if($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $metaFile)) { $existing=$true } else {
    $listing=@(& rclone lsf 'hfm-drive:' --dirs-only --drive-root-folder-id $driveId --retries 2)
    if($LASTEXITCODE -ne 0){throw 'Cannot verify absence of native state'}
    if($listing -contains 'mt5-native-state/'){throw 'State directory exists but manifest unavailable; refuse unsafe overwrite'}
  }
  $previous=$null
  if($existing) {
    $previous=Get-Content -LiteralPath $metaFile -Raw | ConvertFrom-Json
    if($previous.symbol -ne 'XAUUSD_EXNESS' -or $previous.snapshot_sha256 -notmatch '^[a-f0-9]{64}$' -or
       $previous.slot -notin @('a','b') -or $previous.last_month -notmatch '^202[3-6](0[1-9]|1[0-2])$') {
      throw 'Native custom history state.json malformed; refusing unsafe restore'
    }
  }
  if($Mode -eq 'restore') {
    if($existing) {
      $slot=if($previous.slot -eq 'a'){$remoteZipA}else{$remoteZipB}
      # Immutable workflow cache is optional. The Drive manifest remains the
      # source of truth; cache MUST match its SHA256 before extraction.
      $cachedZip=if($env:EXNESS_SNAPSHOT_CACHE_PATH){$env:EXNESS_SNAPSHOT_CACHE_PATH}else{''}
      $cacheVerified=$false
      if($cachedZip -and (Test-Path -LiteralPath $cachedZip -PathType Leaf)){
        $candidateHash=(Get-FileHash -LiteralPath $cachedZip -Algorithm SHA256).Hash.ToLowerInvariant()
        if($candidateHash -ceq $previous.snapshot_sha256){
          Copy-Item -LiteralPath $cachedZip -Destination $zip -Force
          $cacheVerified=$true
          Write-Host 'EXNESS_RESTORE_SOURCE=github-cache sha256_verified=true'
        }else{
          Write-Host 'EXNESS_RESTORE_CACHE_REJECTED sha256_mismatch=true; using Drive'
          Remove-Item -LiteralPath $cachedZip -Force -ErrorAction SilentlyContinue
        }
      }
      if(-not $cacheVerified){
        & rclone copyto $slot $zip --drive-root-folder-id $driveId --retries 2
        if($LASTEXITCODE -ne 0){ throw 'Native custom history snapshot missing' }
        Write-Host 'EXNESS_RESTORE_SOURCE=drive'
      }
      $sha=(Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
      if($sha -cne $previous.snapshot_sha256){ throw 'Native custom history snapshot SHA256 mismatch' }
      if(-not $cacheVerified -and $cachedZip){
        New-Item -ItemType Directory -Force -Path (Split-Path $cachedZip -Parent)|Out-Null
        Copy-Item -LiteralPath $zip -Destination $cachedZip -Force
        Write-Host 'EXNESS_CACHE_POPULATED sha256_verified=true'
      }
      if(Test-Path -LiteralPath $custom){
        # A freshly installed MT5 may pre-create bases/Custom even on an empty runner.
        # Never merge snapshot data into this directory: move it aside on the isolated runner.
        if($env:GITHUB_ACTIONS -ne 'true'){throw 'Refuse moving existing desktop Custom history outside isolated CI'}
        $quarantine=Join-Path $work 'preexisting-runner-custom'
        if(Test-Path -LiteralPath $quarantine){throw 'Runner quarantine path is unexpectedly populated'}
        Move-Item -LiteralPath $custom -Destination $quarantine
        Write-Host 'Preserved default CI runner Custom directory separately before restoring verified snapshot.'
      }
      Expand-Archive -LiteralPath $zip -DestinationPath $root -Force
      if(-not (Test-Path -LiteralPath $custom -PathType Container)){ throw 'Custom history archive did not restore a Custom directory' }
      Write-Host "Restored verified MT5 Custom history, checkpoint=$($previous.last_month); imported_months=$(@($previous.imported_months).Count)"
      "EXNESS_LAST_MONTH=$($previous.last_month)" >> $env:GITHUB_ENV
    } else {
      Write-Host 'No previous native state checkpoint: starting a fresh MT5 Custom symbol import.'
      'EXNESS_LAST_MONTH=' >> $env:GITHUB_ENV
    }
    $global:LASTEXITCODE=0
    return
  }
  if($Month -notmatch '^202[3-6](0[1-9]|1[0-2])$') { throw 'Invalid snapshot month' }
  if(-not (Test-Path -LiteralPath $custom -PathType Container)){ throw 'No MT5 Custom history exists to snapshot' }
  if(@(Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq (Join-Path $env:MT5_HOME 'terminal64.exe') }).Count -gt 0) {
    throw 'Cannot snapshot while MT5 terminal is running'
  }
  if($Backfill){
    if($Month -notmatch '^2025(0[7-9]|1[0-2])$' -or -not $existing -or $previous.last_month -ne '202612'){
      throw 'Backfill month invalid or full 2026 checkpoint unavailable'
    }
    if(@($previous.imported_months) -contains $Month -and $Month -ne '202507'){
      throw 'Month already backfilled; refuse duplication'
    }
  } elseif($existing -and $Month -le $previous.last_month){
    throw 'Refusing duplicate or regressive checkpoint'
  }
  # A/B slots: the currently referenced snapshot is never touched before the new one verifies.
  $slotName=if($existing -and $previous.slot -eq 'a'){'b'}else{'a'}
  $target=if($slotName -eq 'a'){$remoteZipA}else{$remoteZipB}
  Compress-Archive -LiteralPath $custom -DestinationPath $zip -CompressionLevel Optimal -Force
  if(-not (Test-Path -LiteralPath $zip)){throw 'Failed to create portable native history snapshot'}
  $hash=(Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
  if((Get-Item -LiteralPath $zip).Length -gt 8GB){throw 'Native snapshot exceeds 8 GiB safety limit'}
  & rclone copyto $zip $target --drive-root-folder-id $driveId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Native snapshot upload failed'}
  & rclone copyto $target $check --drive-root-folder-id $driveId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Native snapshot readback failed'}
  if((Get-FileHash -LiteralPath $check -Algorithm SHA256).Hash.ToLowerInvariant() -cne $hash){
    throw 'Native snapshot readback SHA256 mismatch'
  }
  $all=@()
  if($existing){$all=@($previous.imported_months)}
  $all+= $Month
  $all=@($all | Sort-Object -Unique)
  $checkpointMonth=if($Backfill){$previous.last_month}else{$Month}
  $result= [ordered]@{
    schema_version=1
    symbol='XAUUSD_EXNESS'
    slot=$slotName
    snapshot_sha256=$hash
    snapshot_bytes=[long](Get-Item -LiteralPath $zip).Length
    last_month=$checkpointMonth
    imported_months=$all
    updated_utc=[datetime]::UtcNow.ToString('o')
    provider='Exness'
    HFM_equivalent=$false
    mt5_import_readback_per_month_verified=$true
    complete_requested_months=($all.Count -eq 24)
  }
  $result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $manifest -Encoding utf8
  & rclone copyto $manifest $remoteMeta --drive-root-folder-id $driveId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Native state manifest upload failed'}
  $checkManifest=Join-Path $work 'manifest-readback.json'
  & rclone copyto $remoteMeta $checkManifest --drive-root-folder-id $driveId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Native state manifest readback failed'}
  if((Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash -cne
     (Get-FileHash -LiteralPath $checkManifest -Algorithm SHA256).Hash) {
    throw 'Native state manifest SHA256 readback failed'
  }
  Write-Host "Durable native MT5 Custom history snapshot verified, last_month=$checkpointMonth imported_months=$($all.Count), slot=$slotName"
} finally {
  Remove-Item -LiteralPath $cfg,$zip,$check -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
 -or -not $existing -or $previous.last_month -ne '202612' -or
       @($previous.imported_months) -contains '202512') {
      throw 'Backfill requires complete 2026 checkpoint and unimported December 2025'
    }
  } elseif($existing -and $Month -le $previous.last_month){
    throw 'Refusing duplicate or regressive checkpoint'
  }
  # A/B slots: the currently referenced snapshot is never touched before the new one verifies.
  $slotName=if($existing -and $previous.slot -eq 'a'){'b'}else{'a'}
  $target=if($slotName -eq 'a'){$remoteZipA}else{$remoteZipB}
  Compress-Archive -LiteralPath $custom -DestinationPath $zip -CompressionLevel Optimal -Force
  if(-not (Test-Path -LiteralPath $zip)){throw 'Failed to create portable native history snapshot'}
  $hash=(Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
  if((Get-Item -LiteralPath $zip).Length -gt 8GB){throw 'Native snapshot exceeds 8 GiB safety limit'}
  & rclone copyto $zip $target --drive-root-folder-id $driveId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Native snapshot upload failed'}
  & rclone copyto $target $check --drive-root-folder-id $driveId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Native snapshot readback failed'}
  if((Get-FileHash -LiteralPath $check -Algorithm SHA256).Hash.ToLowerInvariant() -cne $hash){
    throw 'Native snapshot readback SHA256 mismatch'
  }
  $all=@()
  if($existing){$all=@($previous.imported_months)}
  $all+= $Month
  $all=@($all | Sort-Object -Unique)
  $checkpointMonth=if($Backfill){$previous.last_month}else{$Month}
  $result= [ordered]@{
    schema_version=1
    symbol='XAUUSD_EXNESS'
    slot=$slotName
    snapshot_sha256=$hash
    snapshot_bytes=[long](Get-Item -LiteralPath $zip).Length
    last_month=$checkpointMonth
    imported_months=$all
    updated_utc=[datetime]::UtcNow.ToString('o')
    provider='Exness'
    HFM_equivalent=$false
    mt5_import_readback_per_month_verified=$true
    complete_requested_months=($all.Count -eq 24)
  }
  $result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $manifest -Encoding utf8
  & rclone copyto $manifest $remoteMeta --drive-root-folder-id $driveId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Native state manifest upload failed'}
  $checkManifest=Join-Path $work 'manifest-readback.json'
  & rclone copyto $remoteMeta $checkManifest --drive-root-folder-id $driveId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Native state manifest readback failed'}
  if((Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash -cne
     (Get-FileHash -LiteralPath $checkManifest -Algorithm SHA256).Hash) {
    throw 'Native state manifest SHA256 readback failed'
  }
  Write-Host "Durable native MT5 Custom history snapshot verified, last_month=$checkpointMonth imported_months=$($all.Count), slot=$slotName"
} finally {
  Remove-Item -LiteralPath $cfg,$zip,$check -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
