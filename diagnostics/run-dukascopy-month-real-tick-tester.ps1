param()
$ErrorActionPreference='Stop'
$mt5Home=$env:MT5_HOME
if($env:GITHUB_ACTIONS -ne 'true' -or $env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD){throw 'Demo-only context required'}
$proof=Get-Content (Join-Path $env:GITHUB_WORKSPACE 'output/p1-month-tick-import.json') -Raw|ConvertFrom-Json
if($proof.status -ne 'verified_native_custom_symbol_tick_readback'){throw 'P1 readback not verified'}
$source=Join-Path $env:GITHUB_WORKSPACE 'diagnostics/Dukascopy_Control_EA.mq5'
$dest=Join-Path $mt5Home 'MQL5/Experts/Dukascopy_Control_EA.mq5'
$log=Join-Path $env:RUNNER_TEMP 'pilot-control-compile.log'
Copy-Item $source $dest -Force
Remove-Item ([IO.Path]::ChangeExtension($dest,'.ex5')) -Force -ErrorAction SilentlyContinue
$c=Start-Process -FilePath (Join-Path $mt5Home 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$log+'"') -PassThru
if(!$c.WaitForExit(120000) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Control EA failed to compile'}
$results=@()
foreach($model in @(4,1)){
 $reportName="duka-month-control-model-$model.htm"
 $report=Join-Path $mt5Home $reportName
 $ini=Join-Path $env:RUNNER_TEMP "pilot-tester-$model.ini"
 $contents=@"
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
[Tester]
Expert=Dukascopy_Control_EA.ex5
Symbol=XAUUSD_DUKASCOPY_M1
Period=M5
Model=$model
Optimization=0
FromDate=2024.03.01
ToDate=2024.04.01
Deposit=1000
Currency=USD
Leverage=1000
Report=$reportName
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
 Set-Content $ini -Value $contents -Encoding Unicode
 Remove-Item $report -Force -ErrorAction SilentlyContinue
 $p=Start-Process -FilePath (Join-Path $mt5Home 'terminal64.exe') -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
 try{if(!$p.WaitForExit(300000)){throw "MT5 tester model $model timed out"}}
 finally{if(!$p.HasExited){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue}}
 if(!(Test-Path $report) -or (Get-Item $report).Length -lt 1000){throw "No tester report model $model"}
 $metricFile=Join-Path $env:RUNNER_TEMP "pilot-model-$model.json"
 & ./scripts/parse-tester-report.ps1 -ReportPath $report -Stage "p1-pilot-model-$model" -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $metricFile
 $obj=Get-Content $metricFile -Raw|ConvertFrom-Json
 [long]$bars=0;[long]$ticks=0
 [long]::TryParse(([string]$obj.metrics.bars -replace '[, ]',''),[ref]$bars)|Out-Null
 [long]::TryParse(([string]$obj.metrics.ticks -replace '[, ]',''),[ref]$ticks)|Out-Null
 $results+=([ordered]@{model=$model;model_label=if($model -eq 4){'Every Tick Based on Real Ticks'}else{'One Minute OHLC'}
  processed_bars=$bars;processed_tester_ticks=$ticks;report_history_quality=([string]$obj.metrics.history_quality)})
 Write-Host "DUKA_P1_TICK_TESTER model=$model bars=$bars ticks=$ticks quality=$($obj.metrics.history_quality)"
 Remove-Item $report,$ini,$metricFile -Force -ErrorAction SilentlyContinue
}
$real=$results|Where-Object {$_.model -eq 4}|Select-Object -First 1
$ohlc=$results|Where-Object {$_.model -eq 1}|Select-Object -First 1
$status=if($real.processed_bars -gt 0 -and $real.processed_tester_ticks -gt 0){'tester_real_tick_model_processed_nonzero_history'}else{'tester_real_tick_model_no_history'}
$out=Join-Path $env:GITHUB_WORKSPACE 'output/p1-month-tick-tester.json'
[ordered]@{
 status=$status;readback_verified=$true;source_tick_count=[long]$proof.original_tick_count
 run_types=$results
 month_utc='2024-03'
 tester_real_tick_model_requested_and_report_nonzero=($status -eq 'tester_real_tick_model_processed_nonzero_history')
 source_matches_mt5_execution_prices_independently=$false
 production_performance_grade=$false
}|ConvertTo-Json -Depth 6|Set-Content $out -Encoding utf8
if($status -ne 'tester_real_tick_model_processed_nonzero_history'){throw "Real tick model failed to process observed source"}
