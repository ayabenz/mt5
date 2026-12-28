param()
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true' -or !$env:MT5_HOME -or !$env:RCLONE_CONFIG_B64 -or $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'CI-only; required demo credentials absent'}
$years=@(2021,2022,2023,2024,2025,2026)
$homePath=$env:MT5_HOME
$work=Join-Path $env:RUNNER_TEMP 'duka-merged'
$cache=Join-Path $env:GITHUB_WORKSPACE '.dukascopy-merged-cache'
$zipPath=Join-Path $cache 'Custom.zip'
$metaPath=Join-Path $cache 'snapshot.json'
$output=Join-Path $env:GITHUB_WORKSPACE 'output/dukascopy-merged.json'
$cfg=Join-Path $work 'rclone.conf'
$rclone=Join-Path $env:GITHUB_WORKSPACE '.tools/rclone/rclone.exe'
$remote='hfm-drive:XAUUSD/MT5-M1/sharded-2021-2026-v2'
$rootId='13pawD6M5PARXo04gbnAZpIs-GcO1Ex0M'
$custom=Join-Path $homePath 'bases/Custom'
New-Item -ItemType Directory -Force $work,$cache,(Split-Path $output -Parent)|Out-Null
function Download([string]$a,[string]$b){
 & $rclone --config $cfg copyto $a $b --drive-root-folder-id $rootId --retries 3 --log-level ERROR
 if($LASTEXITCODE -ne 0){throw 'Drive transfer failed'}
}
function HashFile([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}
function Build([string]$name,[string]$symbol){
 $src=Join-Path $env:GITHUB_WORKSPACE "src/$name.mq5"
 $dst=Join-Path $homePath "MQL5/Scripts/$name.mq5"
 $log=Join-Path $work "$name.log"
 New-Item -ItemType Directory -Force (Split-Path $dst -Parent)|Out-Null
 $sourceText=Get-Content $src -Raw
 if($symbol -notin @('XAUUSD_DUKASCOPY_2021_2023','XAUUSD_DUKASCOPY_2024_2026')){throw 'Unexpected shard symbol'}
 if(!$sourceText.Contains('XAUUSD_DUKASCOPY_M1')){throw 'Original MQL5 source symbol marker missing'}
 $sourceText=$sourceText.Replace('XAUUSD_DUKASCOPY_M1',$symbol)
 [IO.File]::WriteAllText($dst,$sourceText,[Text.UTF8Encoding]::new($true))
 $exe=[IO.Path]::ChangeExtension($dst,'.ex5')
 Remove-Item $exe -Force -ErrorAction SilentlyContinue
 $p=Start-Process -FilePath (Join-Path $homePath 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$log+'"') -PassThru
 if(!$p.WaitForExit(150000)){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue;throw 'Compile timeout'}
 if(!(Test-Path $exe) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw "Compile failed: $name"}
 Write-Host "DUKA_MERGED_COMPILE_SUCCESS $name"
}
function Run([string]$name,[int]$seconds){
 $ini=Join-Path $work "$name.ini"
 $lines=@('[Common]',"Login=$env:HFM_DEMO_LOGIN","Password=$env:HFM_DEMO_PASSWORD",'Server=HFMarketsGlobal-Demo4','KeepPrivate=0','[Charts]','MaxBars=5000000','[Experts]','Enabled=1','AllowLiveTrading=0','AllowDllImport=0','[StartUp]',"Script=$name",'Symbol=XAUUSD','Period=M1','ShutdownTerminal=1')
 Set-Content -LiteralPath $ini -Value $lines -Encoding Unicode
 $p=Start-Process -FilePath (Join-Path $homePath 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{if(!$p.WaitForExit($seconds*1000)){throw "MT5 script timed out: $name"}}
 finally{if(!$p.HasExited){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue};Remove-Item $ini -Force -ErrorAction SilentlyContinue}
}
function Inspect([string]$z,[string]$m,[string]$fingerprint,[long]$rows){
 if(!(Test-Path $z) -or !(Test-Path $m)){throw 'Incomplete combined cache'}
 $v=Get-Content $m -Raw|ConvertFrom-Json
 if($v.schema_version -ne 2 -or $v.symbol -cne 'XAUUSD_DUKASCOPY_SHARDED' -or $v.resolution -cne 'M1_OHLC_NOT_TICKS' -or
    $v.source_digest -cne $fingerprint -or [long]$v.bars -ne $rows -or $v.archive_sha256 -notmatch '^[a-f0-9]{64}$'){throw 'Invalid combined cache manifest'}
 if((HashFile $z) -cne $v.archive_sha256){throw 'Combined history SHA mismatch'}
 Add-Type -AssemblyName System.IO.Compression
 $archive=[IO.Compression.ZipFile]::OpenRead($z)
 try{
  if($archive.Entries.Count -lt 1){throw 'Empty archive'}
  foreach($e in $archive.Entries){
   $name=$e.FullName.Replace('\','/')
   if(!$name.StartsWith('Custom/') -or $name.Contains('..') -or $name.Contains(':')){throw 'Unsafe archive path'}
  }
 }finally{$archive.Dispose()}
 return $v
}
function CheckYear([int]$year,[long]$expected,[string]$symbol){
 Build 'Dukascopy_M1_Verify' $symbol
 $job=Join-Path $homePath 'MQL5/Files/dukascopy-m1-verify-job.txt'
 $result=Join-Path $homePath 'MQL5/Files/dukascopy-m1-verified.txt'
 [IO.File]::WriteAllLines($job,@("$year","$expected"))
 Remove-Item $result -Force -ErrorAction SilentlyContinue
 Run 'Dukascopy_M1_Verify' 240
 if(!(Test-Path $result)){throw "No CopyRates response for $year"}
 $parts=((Get-Content $result -Raw).Trim() -split ',')
 if($parts.Count -ne 5 -or $parts[0] -cne 'SUCCESS' -or $parts[1] -ne "$year" -or [long]$parts[2] -ne $expected){
  Write-Host "DUKA_MERGED_VERIFY_FAILURE year=$year status=$($parts[0]) reason=$($parts[1])"
  throw "Historical readback failed for $year"
 }
 Write-Host "DUKA_MERGED_YEAR_VERIFIED year=$year bars=$expected"
}
try{
 [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
 $sources=[ordered]@{}
 $total=0L
 $parts=@()
 foreach($year in $years){
  $manifest=Join-Path $work "$year.json"
  Download "hfm-drive:XAUUSD/M1/$year.manifest.json" $manifest
  $s=Get-Content $manifest -Raw|ConvertFrom-Json
  if($s.source -cne 'Dukascopy via pinned dukascopy-node' -or $s.symbol -cne 'XAUUSD' -or
     $s.timeframe -cne 'M1' -or $s.source_has_bid_ask_volume -ne $true -or
     $s.parquet_sha256 -notmatch '^[a-f0-9]{64}$' -or [long]$s.rows -lt 1000){throw "Invalid source $year"}
  $sources["$year"]=[ordered]@{sha=$s.parquet_sha256;rows=[long]$s.rows}
  $parts+=("{0}:{1}:{2}" -f $year,$s.parquet_sha256,$s.rows)
  $total+=[long]$s.rows
 }
 $bytes=[Text.Encoding]::UTF8.GetBytes(($parts -join '|'))
 $digest=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
 Write-Host "DUKA_MERGED_SOURCE_VERIFIED years=6 bars=$total"
 $origin='none'
 if((Test-Path $zipPath) -and (Test-Path $metaPath)){
  $metadata=Inspect $zipPath $metaPath $digest $total
  $origin='github-actions'
 }else{
  $driveMeta=Join-Path $work 'drive-meta.json'
  & $rclone --config $cfg copyto "$remote.native.json" $driveMeta --drive-root-folder-id $rootId --retries 1 --low-level-retries 1 --log-level CRITICAL 2>$null
  if($LASTEXITCODE -eq 0 -and (Test-Path $driveMeta)){
   Download "$remote.native.zip" $zipPath
   $metadata=Inspect $zipPath $driveMeta $digest $total
   Copy-Item $driveMeta $metaPath -Force
   $origin='google-drive'
  }
 }
 if($origin -ne 'none'){
  if(Test-Path $custom){Move-Item $custom (Join-Path $work 'runner-original-Custom')}
  Expand-Archive $zipPath -DestinationPath (Join-Path $homePath 'bases') -Force
  Write-Host "DUKA_MERGED_CACHE_RESTORED source=$origin"
 }else{
  foreach($year in $years){
   $symbol=if($year -le 2023){'XAUUSD_DUKASCOPY_2021_2023'}else{'XAUUSD_DUKASCOPY_2024_2026'}
   Build 'Dukascopy_M1_Importer' $symbol
   $parquet=Join-Path $work "$year.parquet"
   $csv=Join-Path $work "$year.csv"
   $prepared=Join-Path $work "$year.prepared.json"
   Download "hfm-drive:XAUUSD/M1/$year.parquet" $parquet
   & python scripts/prepare-dukascopy-mt5-m1.py --parquet $parquet --manifest (Join-Path $work "$year.json") --csv $csv --report $prepared --year $year
   if($LASTEXITCODE -ne 0){throw "Source conversion failed $year"}
   $input=Join-Path $homePath 'MQL5/Files/dukascopy-m1.csv'
   New-Item -ItemType Directory -Force (Split-Path $input -Parent)|Out-Null
   Copy-Item $csv $input -Force
   $result=Join-Path $homePath 'MQL5/Files/dukascopy-m1-result.txt'
   Remove-Item $result -Force -ErrorAction SilentlyContinue
   Run 'Dukascopy_M1_Importer' 1200
   if(!(Test-Path $result)){throw "No importer response $year"}
   $r=((Get-Content $result -Raw).Trim() -split ',')
   if($r.Count -ne 5 -or $r[0] -cne 'SUCCESS' -or $r[1] -ne "$year" -or [long]$r[2] -ne [long]$sources["$year"].rows){throw "Importer rejected $year"}
   Write-Host "DUKA_MERGED_YEAR_IMPORTED year=$year bars=$($r[2])"
   Remove-Item $input,$csv,$parquet,$result -Force -ErrorAction SilentlyContinue
   CheckYear $year ([long]$sources["$year"].rows) $symbol
  }
 }
 foreach($year in $years){
  $symbol=if($year -le 2023){'XAUUSD_DUKASCOPY_2021_2023'}else{'XAUUSD_DUKASCOPY_2024_2026'}
  CheckYear $year ([long]$sources["$year"].rows) $symbol
 }
 if($origin -eq 'none'){
  if(@(Get-Process terminal64 -ErrorAction SilentlyContinue).Count -gt 0){throw 'MT5 still running'}
  Compress-Archive -LiteralPath $custom -DestinationPath $zipPath -CompressionLevel Optimal -Force
  $metadata=[ordered]@{schema_version=2;symbol='XAUUSD_DUKASCOPY_SHARDED';resolution='M1_OHLC_NOT_TICKS';shards=@('XAUUSD_DUKASCOPY_2021_2023','XAUUSD_DUKASCOPY_2024_2026');bars=$total;years=$years;source_digest=$digest;source_years=$sources;archive_sha256=(HashFile $zipPath)}
  $metadata|ConvertTo-Json -Depth 6|Set-Content $metaPath -Encoding utf8
  $null=Inspect $zipPath $metaPath $digest $total
  Download $zipPath "$remote.native.zip"
  $readback=Join-Path $work 'readback.zip'
  Download "$remote.native.zip" $readback
  if((HashFile $readback) -cne $metadata.archive_sha256){throw 'Drive readback SHA mismatch'}
  Download $metaPath "$remote.native.json"
  Write-Host 'DUKA_MERGED_DRIVE_CACHE_VERIFIED=true'
  $origin='new-import'
 }
 [ordered]@{status='verified';symbol='XAUUSD_DUKASCOPY_SHARDED';shard_symbols=@('XAUUSD_DUKASCOPY_2021_2023','XAUUSD_DUKASCOPY_2024_2026');years=$years;total_bars=$total;resolution='M1_OHLC_NOT_TICKS';source_digest=$digest;archive_sha256=$metadata.archive_sha256;cache_source=$origin;real_ticks=$false;drive_snapshot_verified=$true}|ConvertTo-Json -Depth 5|Set-Content $output -Encoding utf8
 Write-Host "DUKA_MERGED_VERIFIED years=6 bars=$total shards=2 origin=$origin"
}finally{
 Remove-Item $cfg -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\RCLONE_CONFIG_B64,Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
