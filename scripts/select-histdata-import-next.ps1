$ErrorActionPreference='Stop'
$last=$env:HISTDATA_LAST_MONTH
if($last -and $last -notmatch '^202[3-6](0[1-9]|1[0-2])$') { throw 'Native MT5 checkpoint month is invalid' }
$next=if($last){[datetime]::ParseExact($last,'yyyyMM',[Globalization.CultureInfo]::InvariantCulture).AddMonths(1)}else{[datetime]'2023-01-01'}
$quarantined=@()
$driveRoot='1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$cfg=$null
try {
  while($next -le [datetime]'2026-11-01') {
    $ym=$next.ToString('yyyyMM')
    if($ym -in @('202310','202410','202510')) {
      $quarantined+=$ym
      $next=$next.AddMonths(1)
      continue
    }
    if($ym -ge '202606') {
      # Fail closed: a completed archive does not mean the timestamp chronology is valid.
      if([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)){throw 'Cannot select post-May 2026 month without Google Drive audit credentials'}
      if(-not $cfg) {
        $cfg=Join-Path $env:RUNNER_TEMP 'histdata-selector-rclone.conf'
        [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
        $env:RCLONE_CONFIG=$cfg
      }
      $tmp=Join-Path $env:RUNNER_TEMP "histdata-audit-$ym.json"
      $tmpManifest=Join-Path $env:RUNNER_TEMP "histdata-manifest-$ym.json"
      $base="hfm-drive:HistData/XAUUSD/ticks/2026/$ym"
      & rclone copyto "$base/audit.json" $tmp --drive-root-folder-id $driveRoot --retries 2 --log-level CRITICAL
      if($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $tmp)){throw "Source audit for $ym is unavailable; native import not permitted"}
      & rclone copyto "$base/manifest.json" $tmpManifest --drive-root-folder-id $driveRoot --retries 2 --log-level CRITICAL
      if($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $tmpManifest)){throw "Source manifest for $ym unavailable"}
      $audit=Get-Content -LiteralPath $tmp -Raw | ConvertFrom-Json
      $source=Get-Content -LiteralPath $tmpManifest -Raw | ConvertFrom-Json
      if($audit.month -ne $ym -or $source.month -ne $ym -or $audit.source_sha256 -cne $source.sha256 -or
         $audit.zip_sha256_verified -ne $true -or [long]$audit.rows -le 0) {
        throw "Audit/manifest SHA256 or month validation failed for $ym"
      }
      $clean=($audit.status -eq 'structurally_valid' -and [long]$audit.timestamp_regressions -eq 0)
      $boundedOneSecondCandidate=(
        $ym -ge '202606' -and $ym -le '202611' -and
        $audit.status -eq 'needs_review' -and
        [long]$audit.timestamp_regressions -gt 0 -and
        [long]$audit.unclassified_timestamp_regressions -eq [long]$audit.timestamp_regressions -and
        [long]$audit.suspected_dst_clock_overlaps -eq 0
      )
      # Importer independently verifies EVERY raw backward step is <=1000ms and
      # in the same day, otherwise the month is rejected without state snapshot.
      if((-not $clean -and -not $boundedOneSecondCandidate) -or
         [long]$audit.rows_invalid -ne 0 -or [long]$audit.crossed_or_invalid_spreads -ne 0) {
        Write-Host "Quarantining ${ym}: tick audit does not meet correction policy."
        $quarantined+=$ym
        $next=$next.AddMonths(1)
        continue
      }
      if($boundedOneSecondCandidate){
        Write-Host "Month ${ym}: provisional one-second correction selected; importer must enforce magnitude and same-day guard."
      }
    }
    break
  }
} finally {
  if($cfg) { Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue }
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
$complete=$next -gt [datetime]'2026-11-01'
$month=if($complete){''}else{$next.ToString('yyyyMM')}
if(-not $env:GITHUB_OUTPUT){throw 'GITHUB_OUTPUT missing'}
"month=$month" >> $env:GITHUB_OUTPUT
"complete=$($complete.ToString().ToLowerInvariant())" >> $env:GITHUB_OUTPUT
"quarantined=$($quarantined -join ',')" >> $env:GITHUB_OUTPUT
if($env:GITHUB_STEP_SUMMARY) {
  "### HistData native import checkpoint" >> $env:GITHUB_STEP_SUMMARY
  "Previously imported through: $($last)" >> $env:GITHUB_STEP_SUMMARY
  if($quarantined.Count -gt 0) {
    "Clock-overlap months intentionally quarantined: $($quarantined -join ', ')." >> $env:GITHUB_STEP_SUMMARY
  }
  "Next import month: $month; exhausted available non-ambiguous months: $complete" >> $env:GITHUB_STEP_SUMMARY
}
Write-Host "Resume next month=$month; checkpoint=$last; quarantined=$($quarantined -join ','); no remaining=$complete"
