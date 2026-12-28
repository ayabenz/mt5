param([Parameter(Mandatory=$true)][ValidateRange(2021,2026)][int]$Year)
$ErrorActionPreference='Stop'
$homePath=$env:MT5_HOME
if($env:GITHUB_ACTIONS -ne 'true' -or !$homePath -or !$env:RCLONE_CONFIG_B64 -or $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'Require isolated CI with demo-only account and Drive secrets'}
$work=Join-Path $env:RUNNER_TEMP "dukascopy-year-$Year"
$cache=Join-Path $env:GITHUB_WORKSPACE ".dukascopy-bundle-cache/$Year.zip"
$cfg=Join-Path $work 'drive.conf'
$rclone=Join-Path $env:GITHUB_WORKSPACE '.tools/rclone/rclone.exe'
$custom=Join-Path $homePath 'bases/Custom'
New-Item -ItemType Directory -Force $work | Out-Null
function Transfer([string]$source,[string]$target){
 & $rclone --config $cfg copyto $source $target --drive-root-folder-id '13pawD6M5PARXo04gbnAZpIs-GcO1Ex0M' --retries 2 --log-level ERROR
 if($LASTEXITCODE -ne 0){throw 'Drive metadata/market data unavailable'}
}
try{
 [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
 $original=Join-Path $work 'source.json'
 $native=Join-Path $work 'snapshot.json'
 Transfer "hfm-drive:XAUUSD/M1/$Year.manifest.json" $original
 Transfer "hfm-drive:XAUUSD/MT5-M1/$Year.native.json" $native
 $source=Get-Content $original -Raw|ConvertFrom-Json
 $meta=Get-Content $native -Raw|ConvertFrom-Json
 if($source.symbol -cne 'XAUUSD' -or $source.timeframe -cne 'M1' -or
    $source.parquet_sha256 -notmatch '^[a-f0-9]{64}$' -or
    [long]$source.rows -lt 1000 -or $source.source_has_bid_ask_volume -ne $true -or
    $meta.year -ne $Year -or $meta.symbol -cne 'XAUUSD_DUKASCOPY_M1' -or
    $meta.source_resolution -cne 'M1_OHLC_NOT_TICKS' -or
    $meta.source_parquet_sha256 -cne $source.parquet_sha256 -or
    [long]$meta.source_rows -ne [long]$source.rows -or
    $meta.native_archive_sha256 -notmatch '^[a-f0-9]{64}$'){throw 'Source or native cache provenance mismatch'}
 if(!(Test-Path $cache)){throw "Missing verified bundle year $Year"}
 if((Get-FileHash $cache -Algorithm SHA256).Hash.ToLowerInvariant() -cne $meta.native_archive_sha256){throw 'Cached archive SHA256 mismatch'}
 Add-Type -AssemblyName System.IO.Compression
 $z=[IO.Compression.ZipFile]::OpenRead($cache)
 try{
  if($z.Entries.Count -lt 1){throw 'Native MT5 archive empty'}
  foreach($e in $z.Entries){
   $name=$e.FullName.Replace('\','/')
   if(!$name.StartsWith('Custom/') -or $name.Contains('..') -or $name.Contains(':')){throw 'Unsafe archive path'}
  }
 }finally{$z.Dispose()}
 if(Test-Path $custom){Move-Item $custom (Join-Path $work 'original-Custom')}
 Expand-Archive -LiteralPath $cache -DestinationPath (Join-Path $homePath 'bases') -Force
 if(!(Test-Path $custom)){throw 'No native custom history after restore'}
 $src=Join-Path $env:GITHUB_WORKSPACE 'src/Dukascopy_M1_Verify.mq5'
 $dst=Join-Path $homePath 'MQL5/Scripts/Dukascopy_M1_Verify.mq5'
 $log=Join-Path $work 'verify-compile.log'
 New-Item -ItemType Directory -Force (Split-Path $dst -Parent)|Out-Null
 Copy-Item $src $dst -Force
 $exe=[IO.Path]::ChangeExtension($dst,'.ex5')
 Remove-Item $exe -Force -ErrorAction SilentlyContinue
 $p=Start-Process -FilePath (Join-Path $homePath 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$log+'"') -PassThru
 if(!$p.WaitForExit(120000)){throw 'Verifier compile timeout'}
 if(!(Test-Path $exe) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Dukascopy cache verifier compile failed'}
 $job=Join-Path $homePath 'MQL5/Files/dukascopy-m1-verify-job.txt'
 $response=Join-Path $homePath 'MQL5/Files/dukascopy-m1-verified.txt'
 New-Item -ItemType Directory -Force (Split-Path $job -Parent)|Out-Null
 [IO.File]::WriteAllLines($job,@("$Year","$($source.rows)"))
 Remove-Item $response -Force -ErrorAction SilentlyContinue
 $ini=Join-Path $work 'verify.ini'
 $iniLines=@('[Common]',"Login=$env:HFM_DEMO_LOGIN","Password=$env:HFM_DEMO_PASSWORD",'Server=HFMarketsGlobal-Demo4','KeepPrivate=0','[Charts]','MaxBars=2000000','[Experts]','Enabled=1','AllowLiveTrading=0','AllowDllImport=0','[StartUp]','Script=Dukascopy_M1_Verify','Symbol=XAUUSD','Period=M1','ShutdownTerminal=1')
 Set-Content $ini -Value $iniLines -Encoding Unicode
 $terminal=Start-Process -FilePath (Join-Path $homePath 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{if(!$terminal.WaitForExit(200000)){throw 'Cache CopyRates verification timed out'}}
 finally{if(!$terminal.HasExited){Stop-Process -Id $terminal.Id -Force -ErrorAction SilentlyContinue}}
 if(!(Test-Path $response)){throw 'No CopyRates cache result'}
 $fields=((Get-Content $response -Raw).Trim() -split ',')
 if($fields.Count -ne 5 -or $fields[0] -cne 'SUCCESS' -or
    $fields[1] -ne "$Year" -or [long]$fields[2] -ne [long]$source.rows){throw 'Cache CopyRates year mismatch'}
 $probeSrc=Join-Path $env:GITHUB_WORKSPACE 'diagnostics/Dukascopy_SpecProbe.mq5'
 $probeDst=Join-Path $homePath 'MQL5/Scripts/Dukascopy_SpecProbe.mq5'
 $probeLog=Join-Path $work 'spec-compile.log'
 Copy-Item $probeSrc $probeDst -Force
 $pc=Start-Process -FilePath (Join-Path $homePath 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$probeDst+'" /log:"'+$probeLog+'"') -PassThru
 if(!$pc.WaitForExit(120000)){throw 'Spec probe compile timeout'}
 if(!(Test-Path ([IO.Path]::ChangeExtension($probeDst,'.ex5'))) -or !(Test-Path $probeLog) -or (Get-Content $probeLog -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Spec probe compile failed'}
 $probeIni=Join-Path $work 'probe.ini'
 $probeResult=Join-Path $homePath 'MQL5/Files/duka-spec-probe.txt'
 $probeSettings=$iniLines.Replace('Dukascopy_M1_Verify','Dukascopy_SpecProbe')
 Set-Content $probeIni -Value $probeSettings -Encoding Unicode
 Remove-Item $probeResult -Force -ErrorAction SilentlyContinue
 $pp=Start-Process -FilePath (Join-Path $homePath 'terminal64.exe') -ArgumentList ('/portable /config:"'+$probeIni+'"') -PassThru
 if(!$pp.WaitForExit(120000)){throw 'Spec probe timeout'}
 if(!(Test-Path $probeResult)){throw 'Missing spec probe result'}
 $spec=((Get-Content $probeResult -Raw).Trim() -split ',')
 if($spec.Count -ne 5){throw 'Malformed spec probe result'}
 Write-Host "DUKA_SYMBOL_SPEC year=$Year custom=$($spec[0]) contract_start=$($spec[1]) contract_expiry=$($spec[2]) trade_mode=$($spec[3]) calc_mode=$($spec[4])"
 $out=Join-Path $env:GITHUB_WORKSPACE "output/year-$Year-cache.json"
 New-Item -ItemType Directory -Force (Split-Path $out -Parent)|Out-Null
 [ordered]@{year=$Year;symbol='XAUUSD_DUKASCOPY_M1';bars=[long]$source.rows;resolution='M1_BID_ASK_OHLC';parquet_sha256=$source.parquet_sha256;archive_sha256=$meta.native_archive_sha256;verified_via_copyrates=$true}|ConvertTo-Json|Set-Content -LiteralPath $out -Encoding UTF8
 Write-Host "DUKA_YEARLY_BACKTEST_CACHE_VERIFIED year=$Year bars=$($source.rows)"
}finally{
 Remove-Item $cfg -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
