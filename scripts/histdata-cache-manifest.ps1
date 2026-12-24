$ErrorActionPreference='Stop'
if([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)){throw 'Missing Drive auth'}
$root='1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$remote='hfm-drive:HistData/XAUUSD/mt5-native-state/state.json'
$work=Join-Path $env:RUNNER_TEMP 'histdata-cache-meta'
New-Item -ItemType Directory -Force -Path $work|Out-Null
$cfg=Join-Path $work 'rclone.conf'
$json=Join-Path $work 'state.json'
try {
 [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
 $env:RCLONE_CONFIG=$cfg
 & rclone copyto $remote $json --drive-root-folder-id $root --retries 2 --log-level ERROR
 if($LASTEXITCODE -ne 0 -or -not (Test-Path $json)){throw 'Cannot read HistData authoritative manifest'}
 $m=Get-Content $json -Raw|ConvertFrom-Json
 if($m.symbol -cne 'XAUUSD_HISTDATA' -or $m.slot -notin @('a','b') -or
    $m.snapshot_sha256 -notmatch '^[a-f0-9]{64}$' -or
    $m.last_month -ne '202611'){throw 'Unexpected HistData manifest metadata'}
 "HISTDATA_SNAPSHOT_CACHE_KEY=histdata-custom-snapshot-$($m.snapshot_sha256)" >> $env:GITHUB_ENV
 "HISTDATA_SNAPSHOT_SHA256=$($m.snapshot_sha256)" >> $env:GITHUB_ENV
 Write-Host "HISTDATA_CACHE_MANIFEST_VALID checkpoint=$($m.last_month) slot=$($m.slot)"
}finally {
 Remove-Item $cfg,$json -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
