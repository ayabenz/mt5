param(
 [Parameter(Mandatory=$true)][ValidateSet(2023,2024)][int]$Year
)
$ErrorActionPreference='Stop'
$homePath=$env:MT5_HOME
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or !$env:HFM_DEMO_PASSWORD -or !(Test-Path (Join-Path $homePath 'terminal64.exe'))){throw 'Demo terminal unavailable'}
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics/Dukascopy_Control_EA.mq5'
$dst=Join-Path $homePath 'MQL5/Experts/Dukascopy_Control_EA.mq5'
$log=Join-Path $env:RUNNER_TEMP 'duka-control-compile.log'
Copy-Item $src $dst -Force
$p=Start-Process -FilePath (Join-Path $homePath 'metaeditor64.exe') -ArgumentList ('/portable /compile:"'+$dst+'" /log:"'+$log+'"') -PassThru
if(!$p.WaitForExit(120000)){throw 'Compile timeout'}
if(!(Test-Path ([IO.Path]::ChangeExtension($dst,'.ex5'))) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Control compilation failed'}
$stats=@()
foreach($month in @(3,10)){
 foreach($mode in @(1,2)){
  $start="$Year."+('{0:D2}' -f $month)+'.03'
  $end="$Year."+('{0:D2}' -f $month)+'.09'
  $name="duka-probe-$Year-$month-$mode"
  $report=Join-Path $homePath "$name.htm"
  $config=Join-Path $env:RUNNER_TEMP "$name.ini"
  $lines=@('[Common]',"Login=$env:HFM_DEMO_LOGIN","Password=$env:HFM_DEMO_PASSWORD",'Server=HFMarketsGlobal-Demo4','KeepPrivate=0','[Charts]','MaxBars=2000000','[Experts]','Enabled=1','AllowLiveTrading=0','AllowDllImport=0','[Tester]','Expert=Dukascopy_Control_EA.ex5','Symbol=XAUUSD_DUKASCOPY_M1','Period=M5',"Model=$mode",'Optimization=0',"FromDate=$start","ToDate=$end",'Deposit=1000000','Currency=IDR','Leverage=1000',"Report=$name.htm",'ReplaceReport=1','ShutdownTerminal=1','UseLocal=1','UseRemote=0','UseCloud=0','Visual=0')
  Set-Content $config -Value $lines -Encoding Unicode
  Remove-Item $report -Force -ErrorAction SilentlyContinue
  $proc=Start-Process -FilePath (Join-Path $homePath 'terminal64.exe') -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
  try{if(!$proc.WaitForExit(180000)){throw 'MT5 probe timeout'}}
  finally{if(!$proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}}
  $metrics=Join-Path $env:GITHUB_WORKSPACE "output/$name.json"
  if(Test-Path $report){
   & ./scripts/parse-tester-report.ps1 -ReportPath $report -Stage 'diagnostic' -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $metrics
   $data=Get-Content $metrics -Raw|ConvertFrom-Json
   $bars=$data.metrics.bars
   $ticks=$data.metrics.ticks
  }else{$bars='missing';$ticks='missing'}
  Write-Host "DUKA_PROBE year=$Year month=$month model=$mode bars=$bars ticks=$ticks"
  # Read only test-synchronization categories; no raw broker journals or account details.
  $safePatterns=[ordered]@{
    starts='(?i)(history|data).*?(begins|starts|available).*?(from|since)'
    missing='(?i)(no history|history not found|missing history|not enough history)'
    waiting='(?i)(waiting for|synchroniz|synchronis|download).*?(history|data|rates|minute)'
    failed='(?i)(history|tester|symbol|data).*?(error|failed|cannot|unavailable)'
  }
  $safeCounts=[ordered]@{}
  foreach($k in $safePatterns.Keys){$safeCounts[$k]=0}
  $dates=@()
  $paths=@((Join-Path $homePath 'Tester/logs'),(Join-Path $homePath 'logs'))
  foreach($parent in $paths){
   if(!(Test-Path $parent)){continue}
   foreach($file in @(Get-ChildItem $parent -Recurse -File -Filter '*.log' -ErrorAction SilentlyContinue|Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 4)){
    foreach($line in @(Get-Content $file.FullName -Tail 1500 -ErrorAction SilentlyContinue)){
     foreach($kind in $safePatterns.Keys){
      if($line -match $safePatterns[$kind]){
       $safeCounts[$kind]++
       foreach($hit in [regex]::Matches($line,'(?<!\d)20(?:2[0-6])[-.](?:0[1-9]|1[0-2])[-.](?:[0-2]\d|3[01])(?!\d)')){
        if($dates.Count -lt 12){$dates+=$hit.Value}
       }
      }
     }
    }
   }
  }
  Write-Host "DUKA_JOURNAL_CATEGORIES year=$Year month=$month model=$mode history_start=$($safeCounts.starts) missing=$($safeCounts.missing) waiting=$($safeCounts.waiting) failed=$($safeCounts.failed) dates=$((@($dates|Select-Object -Unique) -join ';'))"

  $stats+=([ordered]@{year=$Year;month=$month;model=$mode;bars=$bars;ticks=$ticks})
  Remove-Item $report,$config -Force -ErrorAction SilentlyContinue
 }
}

# Controlled infrastructure-only change: USD account denomination removes USD/IDR
# conversion-history requirements. The control EA never sends trading orders.
foreach($month in @(3,10)){
 $start="$Year."+('{0:D2}' -f $month)+'.03'
 $end="$Year."+('{0:D2}' -f $month)+'.09'
 $name="duka-probe-$Year-$month-usd"
 $report=Join-Path $homePath "$name.htm"
 $config=Join-Path $env:RUNNER_TEMP "$name.ini"
 $lines=@('[Common]',"Login=$env:HFM_DEMO_LOGIN","Password=$env:HFM_DEMO_PASSWORD",'Server=HFMarketsGlobal-Demo4','KeepPrivate=0','[Charts]','MaxBars=2000000','[Experts]','Enabled=1','AllowLiveTrading=0','AllowDllImport=0','[Tester]','Expert=Dukascopy_Control_EA.ex5','Symbol=XAUUSD_DUKASCOPY_M1','Period=M5','Model=1','Optimization=0',"FromDate=$start","ToDate=$end",'Deposit=1000','Currency=USD','Leverage=1000',"Report=$name.htm",'ReplaceReport=1','ShutdownTerminal=1','UseLocal=1','UseRemote=0','UseCloud=0','Visual=0')
 Set-Content $config -Value $lines -Encoding Unicode
 Remove-Item $report -Force -ErrorAction SilentlyContinue
 $proc=Start-Process -FilePath (Join-Path $homePath 'terminal64.exe') -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
 try{if(!$proc.WaitForExit(180000)){throw 'USD diagnostic control timeout'}}
 finally{if(!$proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}}
 $metrics=Join-Path $env:GITHUB_WORKSPACE "output/$name.json"
 if((Test-Path $report) -and (Get-Item $report).Length -ge 1000){
  & ./scripts/parse-tester-report.ps1 -ReportPath $report -Stage 'diagnostic-usd' -Symbol 'XAUUSD_DUKASCOPY_M1' -OutPath $metrics
  $data=Get-Content $metrics -Raw|ConvertFrom-Json
  $bars=$data.metrics.bars
  $ticks=$data.metrics.ticks
 }else{$bars='missing';$ticks='missing'}
 Write-Host "DUKA_CURRENCY_PROBE year=$Year month=$month model=1 currency=USD bars=$bars ticks=$ticks"
 $stats+=([ordered]@{year=$Year;month=$month;model=1;currency='USD';bars=$bars;ticks=$ticks})
 Remove-Item $report,$config -Force -ErrorAction SilentlyContinue
}
$out=Join-Path $env:GITHUB_WORKSPACE "output/duka-probe-$Year-summary.json"
$stats|ConvertTo-Json -Depth 5|Set-Content $out -Encoding UTF8
