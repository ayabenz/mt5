param([Parameter(Mandatory=$true)][ValidateSet(2023,2024,2025,2026)][int]$Year)
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true' -or !$env:RCLONE_CONFIG_B64){throw 'Private source unavailable'}
$work=Join-Path $env:RUNNER_TEMP "spread-source-$Year"
$cfg=Join-Path $work 'rclone.conf'
$parquet=Join-Path $work "$Year.parquet"
$manifest=Join-Path $work "$Year.manifest.json"
$out=Join-Path $env:GITHUB_WORKSPACE "output/spread-$Year.json"
$signals=Join-Path $env:GITHUB_WORKSPACE "output/spread-signals-$Year.csv"
$rclone=Join-Path $env:GITHUB_WORKSPACE '.tools/rclone/rclone.exe'
New-Item -ItemType Directory -Force $work |Out-Null
try{
 [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
 foreach($entry in @(@("hfm-drive:XAUUSD/M1/$Year.manifest.json",$manifest),@("hfm-drive:XAUUSD/M1/$Year.parquet",$parquet))){
  & $rclone --config $cfg copyto $entry[0] $entry[1] --drive-root-folder-id '13pawD6M5PARXo04gbnAZpIs-GcO1Ex0M' --retries 3 --log-level ERROR
  if($LASTEXITCODE -ne 0){throw 'Dukascopy verified source download failed'}
 }
 if(!(Test-Path $signals)){throw 'No sanitized signal event CSV'}
 & python research/dukascopy/analyze-spread-sessions.py --year $Year --parquet $parquet --manifest $manifest --signals $signals --output $out
 if($LASTEXITCODE -ne 0){throw 'Spread source/signal analysis failed'}
 $result=Get-Content $out -Raw|ConvertFrom-Json
 if($result.m1_observations -lt 300000 -or $result.mt5_signal_events -lt 1000 -or
    $result.matched_to_exact_m1_start -lt (0.998 * $result.mt5_signal_events)){throw 'Unreliable source-to-signal matching'}
 Write-Host "DUKA_SPREAD_SOURCE_CONFIRMED year=$Year observed_m1=$($result.m1_observations) raw_signals=$($result.mt5_signal_events) exact_matched=$($result.matched_to_exact_m1_start) source_missing=$($result.unmatched_m1_signal_events)"
}finally{
 Remove-Item $cfg,$parquet -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
