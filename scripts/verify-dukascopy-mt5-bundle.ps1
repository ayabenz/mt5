param()
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true' -or !$env:RCLONE_CONFIG_B64 -or !$env:MT5_HOME -or $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'Required isolated CI demo configuration absent'}
$years=@(2021,2022,2023,2024,2025,2026)
$work=Join-Path $env:RUNNER_TEMP 'duka-bundle'
$store=Join-Path $env:GITHUB_WORKSPACE '.dukascopy-bundle-cache'
$report=Join-Path $env:GITHUB_WORKSPACE 'output/dukascopy-mt5-bundle.json'
$cfg=Join-Path $work 'rclone.conf'
$rclone=Join-Path $env:GITHUB_WORKSPACE '.tools/rclone/rclone.exe'
$rootId='13pawD6M5PARXo04gbnAZpIs-GcO1Ex0M'
$terminalHome=$env:MT5_HOME
New-Item -ItemType Directory -Force $work,$store,(Split-Path $report -Parent)|Out-Null
function MoveRemote([string]$a,[string]$b){
 & $rclone --config $cfg copyto $a $b --drive-root-folder-id $rootId --retries 3 --log-level ERROR
 if($LASTEXITCODE -ne 0){throw 'Dukascopy bundle source transfer failed'}
}
function Hash([string]$path){(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
function Compile(){
 $src=Join-Path $env:GITHUB_WORKSPACE 'src/Dukascopy_M1_Verify.mq5'
 $dst=Join-Path $terminalHome 'MQL5/Scripts/Dukascopy_M1_Verify.mq5'
 $log=Join-Path $work 'compile.log'
 New-Item -ItemType Directory -Force (Split-Path $dst -Parent)|Out-Null
 Copy-Item $src $dst -Force
 $exe=[IO.Path]::ChangeExtension($dst,'.ex5')
 Remove-Item $exe -Force -ErrorAction SilentlyContinue
 $p=Start-Process -FilePath (Join-Path $terminalHome 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$log+'"') -PassThru
 if(!$p.WaitForExit(120000)){throw 'Verifier compiler timeout'}
 if(!(Test-Path $exe) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Verifier compile failed'}
}
function RestoreYear([int]$year){
 $native=Join-Path $terminalHome 'bases/Custom'
 $quarantine=Join-Path $work "prior-Custom-$year"
 if(Test-Path $native){Move-Item $native $quarantine}
 Expand-Archive -LiteralPath (Join-Path $store "$year.zip") -DestinationPath (Join-Path $terminalHome 'bases') -Force
 if(!(Test-Path $native)){throw "Native MT5 Custom history absent after restoring year $year"}
}
function VerifyYear([int]$year,[long]$count){
 $job=Join-Path $terminalHome 'MQL5/Files/dukascopy-m1-verify-job.txt'
 $result=Join-Path $terminalHome 'MQL5/Files/dukascopy-m1-verified.txt'
 [IO.File]::WriteAllLines($job,@("$year","$count"))
 Remove-Item $result -Force -ErrorAction SilentlyContinue
 $ini=Join-Path $work "$year.ini"
 $settings=@('[Common]',"Login=$env:HFM_DEMO_LOGIN","Password=$env:HFM_DEMO_PASSWORD",'Server=HFMarketsGlobal-Demo4','KeepPrivate=0','[Charts]','MaxBars=2000000','[Experts]','Enabled=1','AllowLiveTrading=0','AllowDllImport=0','[StartUp]','Script=Dukascopy_M1_Verify','Symbol=XAUUSD','Period=M1','ShutdownTerminal=1')
 Set-Content -LiteralPath $ini -Value $settings -Encoding Unicode
 $p=Start-Process -FilePath (Join-Path $terminalHome 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{if(!$p.WaitForExit(180000)){throw "MT5 readback timeout $year"}}
 finally{if(!$p.HasExited){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue};Remove-Item $ini -Force -ErrorAction SilentlyContinue}
 if(!(Test-Path $result)){throw "No readback result for $year"}
 $v=((Get-Content $result -Raw).Trim() -split ',')
 if($v.Count -ne 5 -or $v[0] -ne 'SUCCESS' -or $v[1] -ne "$year" -or [long]$v[2] -ne $count){
  Write-Host "DUKA_BUNDLE_BAD_YEAR year=$year status=$($v[0]) reason=$($v[1])"
  throw "Native cache bar count mismatch $year"
 }
 Write-Host "DUKA_BUNDLE_COPYRATES_VALID year=$year bars=$count"
}
function ArchiveCheck([string]$zip,[string]$expected){
 if((Hash $zip) -cne $expected){throw 'Immutable annual archive SHA256 mismatch'}
 Add-Type -AssemblyName System.IO.Compression
 $archive=[IO.Compression.ZipFile]::OpenRead($zip)
 try{
  if($archive.Entries.Count -lt 1){throw 'Empty annual history ZIP'}
  foreach($e in $archive.Entries){
   $name=$e.FullName.Replace('\','/')
   if(!$name.StartsWith('Custom/') -or $name.Contains('..') -or $name.Contains(':')){throw 'Unsafe annual history archive'}
  }
 }finally{$archive.Dispose()}
}
try{
 [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
 $total=0L
 $items=@()
 $origin='github-actions'
 foreach($year in $years){
  $srcFile=Join-Path $work "$year.source.json"
  $driveMeta=Join-Path $work "$year.drive.json"
  MoveRemote "hfm-drive:XAUUSD/M1/$year.manifest.json" $srcFile
  $source=Get-Content $srcFile -Raw|ConvertFrom-Json
  if($source.symbol -ne 'XAUUSD' -or $source.timeframe -ne 'M1' -or
     $source.parquet_sha256 -notmatch '^[a-f0-9]{64}$' -or [long]$source.rows -lt 1000){throw "Invalid source manifest $year"}
  MoveRemote "hfm-drive:XAUUSD/MT5-M1/$year.native.json" $driveMeta
  $meta=Get-Content $driveMeta -Raw|ConvertFrom-Json
  if([int]$meta.year -ne $year -or $meta.symbol -ne 'XAUUSD_DUKASCOPY_M1' -or
     $meta.source_resolution -ne 'M1_OHLC_NOT_TICKS' -or
     $meta.source_parquet_sha256 -cne $source.parquet_sha256 -or
     [long]$meta.source_rows -ne [long]$source.rows -or
     $meta.native_archive_sha256 -notmatch '^[a-f0-9]{64}$'){throw "Annual immutable cache manifest mismatch $year"}
  $zip=Join-Path $store "$year.zip"
  if(!(Test-Path $zip) -or (Hash $zip) -cne $meta.native_archive_sha256){
   MoveRemote "hfm-drive:XAUUSD/MT5-M1/$year.native.zip" $zip
   $origin='google-drive'
  }
  ArchiveCheck $zip $meta.native_archive_sha256
  $items+=([ordered]@{year=$year;symbol='XAUUSD_DUKASCOPY_M1';bars=[long]$source.rows;source_sha256=$source.parquet_sha256;archive_sha256=$meta.native_archive_sha256})
  $total+=[long]$source.rows
  Write-Host "DUKA_BUNDLE_ANNUAL_SHA_VERIFIED year=$year bars=$($source.rows)"
 }
 Compile
 foreach($item in $items){
  RestoreYear ([int]$item.year)
  VerifyYear ([int]$item.year) ([long]$item.bars)
 }
 $bundle=[ordered]@{
  status='verified';schema_version=1;market='XAUUSD';period='M1'
  storage='one-cache-bundle-six-native-year-snapshots'
  years=@($years);total_bars=$total;data_source='Dukascopy M1 bid/ask OHLC'
  years_info=$items;cache_source=$origin;is_real_tick_history=$false
  whole_six_year_backtest_in_one_mt5_symbol=$false
  verified_per_year_via_copyrates=$true
 }
 $bundle|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $report -Encoding utf8
 Write-Host "DUKA_BUNDLE_VALIDATED years=6 bars=$total cache_source=$origin"
}finally{
 Remove-Item $cfg -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\RCLONE_CONFIG_B64,Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
