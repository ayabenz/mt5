$ErrorActionPreference='Stop'
$last=$env:HISTDATA_LAST_MONTH
if($last -and $last -notmatch '^202[3-6](0[1-9]|1[0-2])$') { throw 'Native MT5 checkpoint month is invalid' }
$next=if($last){[datetime]::ParseExact($last,'yyyyMM',[Globalization.CultureInfo]::InvariantCulture).AddMonths(1)}else{[datetime]'2023-01-01'}
$quarantined=@()
while($next -le [datetime]'2026-11-01' -and $next.ToString('yyyyMM') -in @('202310','202410','202510','202610')) {
  $quarantined+=$next.ToString('yyyyMM')
  $next=$next.AddMonths(1)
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
