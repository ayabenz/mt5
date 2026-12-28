param()
$ErrorActionPreference='Stop'
$root=$env:GITHUB_WORKSPACE
$terminalHome=$env:MT5_HOME
$month='202609'
$server='HFMarketsGlobal-Demo4'
$archive=Join-Path $terminalHome 'bases/HFMarketsGlobal-Demo4/ticks/XAUUSD/202609.tkc'
if($env:GITHUB_ACTIONS -ne 'true' -or !(Test-Path (Join-Path $terminalHome 'terminal64.exe')) -or
   $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){
 throw 'Isolated Windows HFM demo environment required'
}
if(!(Test-Path $archive) -or (Get-Item $archive).Length -lt 500000){throw 'Verified historical September HFM TKC not restored'}
$original=(Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()
$originalBytes=(Get-Item $archive).Length
$script=Join-Path $terminalHome 'MQL5/Scripts/HFM_Dukascopy_Tick_Compare.mq5'
$ex5=[IO.Path]::ChangeExtension($script,'.ex5')
$log=Join-Path $env:RUNNER_TEMP 'compare-hfm-compile.log'
$config=Join-Path $env:RUNNER_TEMP 'compare-hfm.ini'
$csv=Join-Path $terminalHome 'MQL5/Files/hfm-tick-compare-20260915.csv'
$success=Join-Path $terminalHome 'MQL5/Files/hfm-tick-compare-20260915-result.txt'
$out=Join-Path $root 'output'
New-Item -ItemType Directory -Force $out,(Split-Path $script -Parent),(Split-Path $csv -Parent)|Out-Null
Copy-Item (Join-Path $root 'diagnostics/HFM_Dukascopy_Tick_Compare.mq5') $script -Force
Remove-Item $ex5,$log,$csv,$success -Force -ErrorAction SilentlyContinue
$p=Start-Process -FilePath (Join-Path $terminalHome 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$script+'" /log:"'+$log+'"') -PassThru
if(!$p.WaitForExit(120000)){throw 'HFM comparison script compiler timeout'}
if(!(Test-Path $ex5) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){
 throw 'HFM native tick comparison script compiler failed'
}
$contents=@('[Common]',"Login=$env:HFM_DEMO_LOGIN","Password=$env:HFM_DEMO_PASSWORD",
'Server=HFMarketsGlobal-Demo4','KeepPrivate=0','[Experts]','Enabled=1',
'AllowLiveTrading=0','AllowDllImport=0','[StartUp]',
'Script=HFM_Dukascopy_Tick_Compare','Symbol=XAUUSD','Period=M1','ShutdownTerminal=1')
Set-Content $config -Value $contents -Encoding Unicode
$proc=Start-Process -FilePath (Join-Path $terminalHome 'terminal64.exe') -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
try{if(!$proc.WaitForExit(300000)){throw 'HFM tick sampling exceeded five-minute limit'}}
finally{if(!$proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}}
if(!(Test-Path $csv) -or !(Test-Path $success)){throw 'Missing HFM minute/tick summary'}
$values=(Get-Content $success -Raw).Trim() -split ','
if($values.Count -ne 4 -or $values[0] -ne 'SUCCESS' -or [long]$values[1] -lt 1000 -or
   [long]$values[2] -lt 120 -or [long]$values[3] -ne 0){throw 'HFM source quote integrity or sampling failed'}
# Terminal might update the quote cache online. Never pretend that those quotes
# all came from the immutable Drive archive if TKC bytes changed.
Get-Process terminal64 -ErrorAction SilentlyContinue|Stop-Process -Force -ErrorAction SilentlyContinue
$endHash=(Get-FileHash $archive -Algorithm SHA256).Hash.ToLowerInvariant()
$sourceUnchanged=($original -ceq $endHash)
Copy-Item $csv (Join-Path $out 'hfm-ticks-20260915-minutes.csv') -Force
[ordered]@{
  status='exported_minute_quotes'
  market_source='HFM Demo4 native TKC archive; online supplementation cannot be excluded'
  day_server_time='2026-09-15'
  symbol='XAUUSD'
  server=$server
  total_observed_ticks=[long]$values[1]
  minutes_with_ticks=[long]$values[2]
  invalid_bid_ask_quotes=[long]$values[3]
  source_archive_initial_sha256=$original
  source_archive_sha256_unchanged_after_mt5=$sourceUnchanged
  archive_initial_size_bytes=$originalBytes
  timezone_offset_relative_to_utc='unproven'
  no_broker_orders_sent=$true
} | ConvertTo-Json -Depth 4|Set-Content (Join-Path $out 'hfm-ticks-20260915-provenance.json') -Encoding UTF8
Write-Host "HFM_DUKA_COMPARE_SAMPLED ticks=$($values[1]) minutes=$($values[2]) archive_unchanged=$sourceUnchanged"
Remove-Item $csv,$success,$config,$log -Force -ErrorAction SilentlyContinue
