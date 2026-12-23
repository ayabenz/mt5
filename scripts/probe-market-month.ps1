$ErrorActionPreference = 'Stop'
# Inventory only: a .tkc filename is NOT proof of actual tick coverage.
$month = $env:MT5_ARCHIVE_PROBE_MONTH
if ($month -notmatch '^202[3-6](0[1-9]|1[0-2])
$symbol = $env:MT5_SYMBOL
if ($symbol -notmatch '^XAUUSD[A-Za-z0-9._#-]*$') { throw 'Unexpected symbol' }
$cache = Join-Path $env:GITHUB_WORKSPACE 'market-data-cache'
$terminal = $env:MT5_HOME
$locations = @(
  @{ Source='terminal_bases'; Base=(Join-Path $terminal 'bases') },
  @{ Source='terminal_tester'; Base=(Join-Path $terminal 'Tester\bases') },
  @{ Source='stage_bases'; Base=(Join-Path $cache 'bases') },
  @{ Source='stage_tester'; Base=(Join-Path $cache 'tester-bases') }
)
$found = @()
foreach($location in $locations) {
  $dir = Join-Path $location.Base ("HFMarketsGlobal-Demo4\ticks\" + $symbol)
  $file = Join-Path $dir ($month + '.tkc')
  if (Test-Path -LiteralPath $file -PathType Leaf) {
    $item = Get-Item -LiteralPath $file
    if ($item.Length -gt 0) {
      $found += [ordered]@{ source=$location.Source; bytes=[long]$item.Length; sha256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() }
    }
  }
}
$output = Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Force -Path $output | Out-Null
$report = [ordered]@{
  requested_month=$month
  broker='HFM Demo4'
  symbol=$symbol
  archive_found=($found.Count -gt 0)
  tick_data_provenance='unverified'
  tick_coverage='unverified'
  records=$found
}
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $output 'archive-month-probe.json') -Encoding utf8
Write-Host "Archive-month probe: month=$month; archive_found=$($found.Count -gt 0); sources=$($found.Count); tick coverage still unverified."
) { throw 'Archive month must be YYYYMM between 202301 and 202612' }
$symbol = $env:MT5_SYMBOL
if ($symbol -notmatch '^XAUUSD[A-Za-z0-9._#-]*$') { throw 'Unexpected symbol' }
$cache = Join-Path $env:GITHUB_WORKSPACE 'market-data-cache'
$terminal = $env:MT5_HOME
$locations = @(
  @{ Source='terminal_bases'; Base=(Join-Path $terminal 'bases') },
  @{ Source='terminal_tester'; Base=(Join-Path $terminal 'Tester\bases') },
  @{ Source='stage_bases'; Base=(Join-Path $cache 'bases') },
  @{ Source='stage_tester'; Base=(Join-Path $cache 'tester-bases') }
)
$found = @()
foreach($location in $locations) {
  $dir = Join-Path $location.Base ("HFMarketsGlobal-Demo4\ticks\" + $symbol)
  $file = Join-Path $dir ($month + '.tkc')
  if (Test-Path -LiteralPath $file -PathType Leaf) {
    $item = Get-Item -LiteralPath $file
    if ($item.Length -gt 0) {
      $found += [ordered]@{ source=$location.Source; bytes=[long]$item.Length; sha256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() }
    }
  }
}
$output = Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Force -Path $output | Out-Null
$report = [ordered]@{
  requested_month=$month
  broker='HFM Demo4'
  symbol=$symbol
  archive_found=($found.Count -gt 0)
  tick_data_provenance='unverified'
  tick_coverage='unverified'
  records=$found
}
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $output 'archive-month-probe.json') -Encoding utf8
Write-Host "Archive-month probe: month=$month; archive_found=$($found.Count -gt 0); sources=$($found.Count); tick coverage still unverified."
