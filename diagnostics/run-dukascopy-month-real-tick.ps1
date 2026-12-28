param()
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true' -or !$env:MT5_HOME -or
   $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){
 throw 'P1 pilot must run in Windows GitHub Actions with demo-only terminal'
}
$mt5Home=$env:MT5_HOME
$base=Join-Path $env:GITHUB_WORKSPACE '.pilot-month'
$meta=Get-Content (Join-Path $base 'month-ticks.json') -Raw|ConvertFrom-Json
$csv=Join-Path $base 'month-mt5-ticks.csv'
if($meta.month_utc -ne '2024-03' -or $meta.synthetic_ticks -ne $false -or
   $meta.observed_bid_ask -ne $true -or $meta.ticks -lt 1000000 -or
   !(Test-Path $csv)){throw 'P0 provenance not established'}
if((Get-FileHash $csv -Algorithm SHA256).Hash.ToLowerInvariant() -cne $meta.mt5_csv_sha256){throw 'MT5 import CSV checksum differs from P0 source provenance'}
$files=Join-Path $mt5Home 'MQL5/Files'
$work=Join-Path $env:RUNNER_TEMP 'pilot-real-tick'
New-Item -ItemType Directory -Force $files,$work,(Join-Path $env:GITHUB_WORKSPACE 'output')|Out-Null
$input=Join-Path $files 'dukascopy-month-real-ticks.csv'
$importResult=Join-Path $files 'dukascopy-month-tick-import-result.txt'
$verifyResult=Join-Path $files 'dukascopy-month-tick-verify-result.txt'
Copy-Item $csv $input -Force
function RunScript([string]$name,[string]$result,[int]$timeout){
 $src=Join-Path $env:GITHUB_WORKSPACE "src/$name.mq5"
 $dst=Join-Path $mt5Home "MQL5/Scripts/$name.mq5"
 $log=Join-Path $work "$name-compile.log"
 Copy-Item $src $dst -Force
 $exe=[IO.Path]::ChangeExtension($dst,'.ex5')
 Remove-Item $exe,$result -Force -ErrorAction SilentlyContinue
 $proc=Start-Process -FilePath (Join-Path $mt5Home 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$log+'"') -PassThru
 if(!$proc.WaitForExit(120000)){throw "Compiler timeout: $name"}
 if(!(Test-Path $exe) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){
  throw "MQL5 $name not compiled; see local Windows runner compiler log"
 }
 $ini=Join-Path $work "$name.ini"
 $lines=@('[Common]',"Login=$env:HFM_DEMO_LOGIN","Password=$env:HFM_DEMO_PASSWORD",
   'Server=HFMarketsGlobal-Demo4','KeepPrivate=0','[Experts]','Enabled=1','AllowLiveTrading=0',
   'AllowDllImport=0','[StartUp]',"Script=$name",'Symbol=XAUUSD','Period=M1','ShutdownTerminal=1')
 Set-Content $ini -Value $lines -Encoding Unicode
 $mt=Start-Process -FilePath (Join-Path $mt5Home 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{if(!$mt.WaitForExit($timeout)){throw "$name terminal timed out"}}
 finally{if(!$mt.HasExited){Stop-Process -Id $mt.Id -Force -ErrorAction SilentlyContinue}}
 if(!(Test-Path $result)){throw "$name result unavailable"}
 $r=(Get-Content $result -Raw).Trim()
 if(!$r.StartsWith('SUCCESS,')){throw "$name failed: $($r.Split(',')[0])"}
 return $r.Split(',')
}
try{
 $import=RunScript 'Dukascopy_Month_RealTick_Import' $importResult 600000
 if([long]$import[1] -ne [long]$meta.ticks -or
    [long]$import[2] -ne [long]$meta.first_ms -or
    [long]$import[3] -ne [long]$meta.last_ms){
  throw 'P1 import count/first/last timestamps do not match Dukascopy source'
 }
 Write-Host "DUKA_P1_TICKS_IMPORTED count=$($import[1])"
 $check=RunScript 'Dukascopy_Month_Tick_Verify' $verifyResult 240000
 if([long]$check[1] -ne [long]$meta.ticks -or
    [long]$check[2] -ne [long]$meta.first_ms -or
    [long]$check[3] -ne [long]$meta.last_ms -or
    [int]$check[4] -ne [int]$meta.active_days -or [long]$check[6] -ne 0){
  throw "P1 CustomTicksReplace readback count/time mismatch with observed source"
 }
 Write-Host "DUKA_P1_REAL_TICK_READBACK_VERIFIED count=$($check[1])"
 $out=Join-Path $env:GITHUB_WORKSPACE 'output/p1-month-tick-import.json'
 [ordered]@{
  status='verified_native_custom_symbol_tick_readback'
  month_utc='2024-03';source='Dukascopy raw bid/ask tick CSV'
  symbol='XAUUSD_DUKASCOPY_M1'
  observed_source_sha256=$meta.source_sha256
  original_tick_count=[long]$meta.ticks
  active_days=[int]$meta.active_days
  native_import_count=[long]$import[1]
  native_copyticksrange_count=[long]$check[1]
  native_copyticksrange_active_days=[int]$check[4]
  first_time_msc=[long]$meta.first_ms
  last_time_msc=[long]$meta.last_ms
  real_tick_test_model_requested=4
  real_tick_strategy_tester_confirmed=$false
  broker_execution_parity_confirmed=$false
 }|ConvertTo-Json|Set-Content $out -Encoding utf8
}finally{
 Remove-Item $input,$importResult,$verifyResult -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
