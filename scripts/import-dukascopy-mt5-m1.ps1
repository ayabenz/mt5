param([Parameter(Mandatory=$true)][ValidateRange(2021,2026)][int]$Year)
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true'){throw 'CI-only native history import'}
if(!$env:MT5_HOME -or !$env:RCLONE_CONFIG_B64 -or $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'MT5/Drive/demo setup missing'}
$work=Join-Path $env:RUNNER_TEMP "dukascopy-$Year"
$cache=Join-Path $env:GITHUB_WORKSPACE ".dukascopy-cache\$Year"
$out=Join-Path $env:GITHUB_WORKSPACE "output\dukascopy-mt5-$Year.json"
$cfg=Join-Path $work 'rclone.conf'
$manifest=Join-Path $work 'source.json'
$archive=Join-Path $cache 'Custom.zip'
$metadata=Join-Path $cache 'snapshot.json'
$remote="hfm-drive:XAUUSD/MT5-M1/$Year"
$rootId='13pawD6M5PARXo04gbnAZpIs-GcO1Ex0M'
$terminalHome=$env:MT5_HOME
$custom=Join-Path $terminalHome 'bases\Custom'
$rclone=Join-Path $env:GITHUB_WORKSPACE '.tools\rclone\rclone.exe'
New-Item -ItemType Directory -Force $work,$cache,(Split-Path $out -Parent) | Out-Null
function Transfer([string]$a,[string]$b){
 & $rclone --config $cfg copyto $a $b --drive-root-folder-id $rootId --retries 2 --log-level ERROR
 if($LASTEXITCODE -ne 0){throw 'Drive transfer failed'}
}
function Validate([string]$z,[string]$m,[string]$sha){
 if(!(Test-Path $z) -or !(Test-Path $m)){throw 'Missing snapshot component'}
 $v=Get-Content $m -Raw|ConvertFrom-Json
 if($v.year -ne $Year -or $v.source_parquet_sha256 -cne $sha -or $v.symbol -cne 'XAUUSD_DUKASCOPY_M1' -or
    $v.source_resolution -cne 'M1_OHLC_NOT_TICKS' -or [long]$v.source_rows -lt 1000 -or $v.native_archive_sha256 -notmatch '^[a-f0-9]{64}$'){throw 'Snapshot manifest inconsistent'}
 if((Get-FileHash $z -Algorithm SHA256).Hash.ToLowerInvariant() -cne $v.native_archive_sha256){throw 'Cached ZIP SHA mismatch'}
 Add-Type -AssemblyName System.IO.Compression
 $zip=[IO.Compression.ZipFile]::OpenRead($z)
 try {
  if($zip.Entries.Count -lt 1){throw 'Empty ZIP'}
  foreach($entry in $zip.Entries){
   $name=$entry.FullName.Replace('\','/')
   if(!$name.StartsWith('Custom/') -or $name.Contains('..') -or $name.Contains(':')){throw 'Unsafe native cache ZIP entry'}
  }
 }finally{$zip.Dispose()}
 return $v
}
function Compile([string]$name){
 $src=Join-Path $env:GITHUB_WORKSPACE "src\$name.mq5"
 $dst=Join-Path $terminalHome "MQL5\Scripts\$name.mq5"
 $log=Join-Path $work "$name.log"
 New-Item -ItemType Directory -Force (Split-Path $dst -Parent)|Out-Null
 Copy-Item $src $dst -Force
 $exe=[IO.Path]::ChangeExtension($dst,'.ex5')
 Remove-Item $exe -Force -ErrorAction SilentlyContinue
 $p=Start-Process -FilePath (Join-Path $terminalHome 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$log+'"') -PassThru
 if(!$p.WaitForExit(150000)){Stop-Process $p.Id -Force -ErrorAction SilentlyContinue;throw 'MetaEditor timed out'}
 if(!(Test-Path $exe) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw "MetaEditor compilation failed: $name"}
 Write-Host "DUKASCOPY_COMPILE_SUCCESS script=$name"
}
function RunScript([string]$name,[int]$timeoutSec){
 $ini=Join-Path $work "$name.ini"
 $cfgText=@"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=HFMarketsGlobal-Demo4
KeepPrivate=0
[Charts]
MaxBars=2000000
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
[StartUp]
Script=$name
Symbol=XAUUSD
Period=M1
ShutdownTerminal=1
"@
 Set-Content -LiteralPath $ini -Value $cfgText -Encoding Unicode
 $p=Start-Process -FilePath (Join-Path $terminalHome 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{
  if(!$p.WaitForExit($timeoutSec*1000)){throw "$name exceeded timeout"}
 }finally{if(!$p.HasExited){Stop-Process $p.Id -Force -ErrorAction SilentlyContinue};Remove-Item $ini -Force -ErrorAction SilentlyContinue}
}
try{
 [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
 Transfer "hfm-drive:XAUUSD/M1/$Year.manifest.json" $manifest
 $source=Get-Content $manifest -Raw|ConvertFrom-Json
 if($source.symbol -cne 'XAUUSD' -or $source.timeframe -cne 'M1' -or
   $source.source -cne 'Dukascopy via pinned dukascopy-node' -or
   $source.parquet_sha256 -notmatch '^[a-f0-9]{64}$' -or
   $source.source_has_bid_ask_volume -ne $true -or [long]$source.rows -lt 1000){throw 'Unverified Dukascopy source'}
 $sha=([string]$source.parquet_sha256).ToLowerInvariant()
 $origin='none'
 if((Test-Path $archive) -and (Test-Path $metadata)){
  $meta=Validate $archive $metadata $sha
  $origin='github-actions'
 }else{
  $driveMeta=Join-Path $work 'drive.json'
  & $rclone --config $cfg copyto "$remote.native.json" $driveMeta --drive-root-folder-id $rootId --retries 1 --low-level-retries 1 --log-level CRITICAL 2>$null
  if($LASTEXITCODE -eq 0 -and (Test-Path $driveMeta)){
   Transfer "$remote.native.zip" $archive
   $meta=Validate $archive $driveMeta $sha
   Copy-Item $driveMeta $metadata -Force
   $origin='google-drive'
  }
 }
 if($origin -ne 'none'){
  if(Test-Path $custom){Move-Item $custom (Join-Path $work 'runner-original-Custom')}
  Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $terminalHome 'bases') -Force
  Write-Host "DUKASCOPY_CACHE_RESTORED source=$origin verified_sha256=true"
 }else{
  $pq=Join-Path $work "$Year.parquet"
  $csv=Join-Path $work 'import.csv'
  $prep=Join-Path $work 'prepared.json'
  Transfer "hfm-drive:XAUUSD/M1/$Year.parquet" $pq
  & python scripts/prepare-dukascopy-mt5-m1.py --parquet $pq --manifest $manifest --csv $csv --report $prep --year $Year
  if($LASTEXITCODE -ne 0){throw 'Parquet verification/preparation failed'}
  Compile 'Dukascopy_M1_Importer'
  $inputCsv=Join-Path $terminalHome 'MQL5\Files\dukascopy-m1.csv'
  New-Item -ItemType Directory -Force (Split-Path $inputCsv -Parent)|Out-Null
  Copy-Item $csv $inputCsv -Force
  $result=Join-Path $terminalHome 'MQL5\Files\dukascopy-m1-result.txt'
  Remove-Item $result -Force -ErrorAction SilentlyContinue
  RunScript 'Dukascopy_M1_Importer' 1200
  if(!(Test-Path $result)){throw 'MQL5 importer returned no result'}
  $fields=((Get-Content $result -Raw).Trim() -split ',')
  Write-Host "DUKASCOPY_IMPORT_RESULT result_code=$($fields[0]) detail=$($fields[1]) imported_bars=$($fields[2]) field_count=$($fields.Count)"
  if($fields.Count -ne 5 -or $fields[0] -cne 'SUCCESS' -or $fields[1] -ne "$Year" -or
     [long]$fields[2] -ne [long]$source.rows){throw 'Imported bar count failed verification'}
  Remove-Item $inputCsv,$csv,$pq,$result -Force -ErrorAction SilentlyContinue
  if(@(Get-Process terminal64 -ErrorAction SilentlyContinue).Count -gt 0){throw 'MT5 still running'}
  if(!(Test-Path $custom)){throw 'No native Custom history after import'}
  Compress-Archive -LiteralPath $custom -DestinationPath $archive -CompressionLevel Optimal -Force
  $meta=[ordered]@{
   year=$Year;symbol='XAUUSD_DUKASCOPY_M1';source_resolution='M1_OHLC_NOT_TICKS'
   source_parquet_sha256=$sha;source_rows=[long]$source.rows
   native_archive_sha256=(Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()
  }
  $meta|ConvertTo-Json|Set-Content $metadata -Encoding utf8
  $null=Validate $archive $metadata $sha
  $origin='imported-from-parquet'
 }
 Compile 'Dukascopy_M1_Verify'
 $job=Join-Path $terminalHome 'MQL5\Files\dukascopy-m1-verify-job.txt'
 $verified=Join-Path $terminalHome 'MQL5\Files\dukascopy-m1-verified.txt'
 [IO.File]::WriteAllLines($job,@("$Year","$($source.rows)"))
 Remove-Item $verified -Force -ErrorAction SilentlyContinue
 RunScript 'Dukascopy_M1_Verify' 240
 if(!(Test-Path $verified)){throw 'MT5 CopyRates check did not execute'}
 $v=((Get-Content $verified -Raw).Trim() -split ',')
 Write-Host "DUKASCOPY_COPYRATES_RESULT status=$($v[0]) reason_or_year=$($v[1]) counted=$($v[2]) fields=$($v.Count)"
 if($v.Count -ne 5 -or $v[0] -cne 'SUCCESS' -or $v[1] -ne "$Year" -or
    [long]$v[2] -ne [long]$source.rows){throw 'MT5 CopyRates cache verification failed'}
 if($origin -eq 'imported-from-parquet'){
  Transfer $archive "$remote.native.zip"
  $readback=Join-Path $work 'readback.zip'
  Transfer "$remote.native.zip" $readback
  if((Get-FileHash $readback -Algorithm SHA256).Hash.ToLowerInvariant() -cne $meta.native_archive_sha256){throw 'Drive snapshot readback SHA mismatch'}
  Transfer $metadata "$remote.native.json"
  Write-Host 'DUKASCOPY_DURABLE_DRIVE_SNAPSHOT=sha256_verified'
 }
 [ordered]@{
  status='verified';year=$Year;symbol='XAUUSD_DUKASCOPY_M1';observed_m1_bars=[long]$v[2]
  source_parquet_sha256=$sha;native_archive_sha256=$meta.native_archive_sha256
  cache_source=$origin;cache_durable_google_drive=$true
  is_real_tick_history=$false;source_bid_ask_volume_retained_in_parquet=$true
  intraminute_ticks_synthesized=$false
 }|ConvertTo-Json|Set-Content $out -Encoding utf8
 Write-Host "DUKASCOPY_MT5_VERIFIED year=$Year bars=$($v[2]) cache=$origin"
}finally{
 Remove-Item $cfg -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\RCLONE_CONFIG_B64,Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
