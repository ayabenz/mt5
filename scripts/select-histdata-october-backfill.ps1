$ErrorActionPreference='Stop'
if([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)){throw 'Drive credentials missing'}
if(-not $env:GITHUB_OUTPUT){throw 'GITHUB_OUTPUT missing'}
$rootId='1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$base='hfm-drive:HistData/XAUUSD'
$cfg=Join-Path $env:RUNNER_TEMP 'histdata-october-selector.conf'
$meta=Join-Path $env:RUNNER_TEMP 'histdata-backfill-state.json'
try {
  [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
  $env:RCLONE_CONFIG=$cfg
  & rclone copyto "$base/mt5-native-state/state.json" $meta --drive-root-folder-id $rootId --retries 2
  if($LASTEXITCODE -ne 0){throw 'Cannot read native state checkpoint'}
  $state=Get-Content $meta -Raw | ConvertFrom-Json
  if($state.symbol -ne 'XAUUSD_HISTDATA' -or $state.last_month -ne '202611' -or
     $state.snapshot_sha256 -notmatch '^[a-f0-9]{64}$'){
    throw 'Final checkpoint metadata is missing or invalid'
  }
  $all=@($state.imported_months)
  if($all.Count -lt 44 -or @($all | Sort-Object -Unique).Count -ne $all.Count){
    throw 'Unexpected duplicate or insufficient native history months'
  }
  $next=@('202310','202410','202510') | Where-Object { $all -notcontains $_ } | Select-Object -First 1
  if($next){
    $stage=Join-Path $env:RUNNER_TEMP "staged-october-$next.json"
    $source=Join-Path $env:RUNNER_TEMP "raw-october-$next.json"
    & rclone copyto "$base/mt5-staging-october-exact-dedup/$next/manifest.json" $stage --drive-root-folder-id $rootId --retries 2
    if($LASTEXITCODE -ne 0){throw 'Deduplicated staging metadata missing'}
    & rclone copyto "$base/ticks/$($next.Substring(0,4))/$next/manifest.json" $source --drive-root-folder-id $rootId --retries 2
    if($LASTEXITCODE -ne 0){throw 'Raw source manifest missing'}
    $m=Get-Content $stage -Raw | ConvertFrom-Json
    $orig=Get-Content $source -Raw | ConvertFrom-Json
    if($m.month -ne $next -or $orig.month -ne $next -or
       $m.source_zip_sha256 -cne $orig.sha256 -or
       $m.output_sha256 -notmatch '^[a-f0-9]{64}$' -or
       [long]$m.discarded_exact_duplicate_rows -le 0 -or
       [long]$m.source_tick_rows -ne [long]$m.retained_tick_rows+[long]$m.discarded_exact_duplicate_rows -or
       $m.exact_match_fraction -ne 1.0 -or
       $m.original_zip_modified -ne $false){
      throw 'October source or replay validation manifest mismatch'
    }
  }
  $complete=[string]::IsNullOrWhiteSpace($next)
  "month=$next" >> $env:GITHUB_OUTPUT
  "complete=$($complete.ToString().ToLowerInvariant())" >> $env:GITHUB_OUTPUT
  Write-Host "HISTDATA_OCTOBER_NEXT=$next imported_count=$($all.Count) complete=$complete"
  if($env:GITHUB_STEP_SUMMARY){
    "October backfill next: $next; original native months: $($all.Count); completed: $complete" >> $env:GITHUB_STEP_SUMMARY
  }
  $global:LASTEXITCODE=0
} finally {
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
