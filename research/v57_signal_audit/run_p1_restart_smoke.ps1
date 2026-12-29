$ErrorActionPreference='Stop'
$root=$env:GITHUB_WORKSPACE
$mt5=$env:MT5_HOME
if(-not $mt5 -or -not (Test-Path (Join-Path $mt5 'terminal64.exe'))){throw 'MT5 missing'}
$editor=Join-Path $mt5 'metaeditor64.exe'
$terminal=Join-Path $mt5 'terminal64.exe'
$source=Join-Path $root 'research/v57_signal_audit'
$out=Join-Path $root 'output/v57-p1-restart'
New-Item -ItemType Directory -Path $out -Force|Out-Null
foreach($item in @(@{name='XAUUSD_MTF_V5_7_P1_Persistent.mq5';dir='Indicators'},
                    @{name='V57_P1_Restart_Driver.mq5';dir='Experts'})){
 $destDir=Join-Path $mt5 ('MQL5/'+$item.dir)
 New-Item -ItemType Directory -Path $destDir -Force|Out-Null
 $dest=Join-Path $destDir $item.name
 $binary=[IO.Path]::ChangeExtension($dest,'.ex5')
 $log=Join-Path $out ($item.name+'.log')
 Copy-Item (Join-Path $source $item.name) $dest -Force
 Remove-Item $binary,$log -Force -ErrorAction SilentlyContinue
 $proc=Start-Process $editor -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$log+'"') -PassThru
 if(-not $proc.WaitForExit(180000)){$proc.Kill();throw 'MetaEditor compile timeout'}
 if(!(Test-Path $binary) -or !(Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){
   if(Test-Path $log){Get-Content $log}
   throw "P1 restart source compile failure $($item.name)"
 }
}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){
 throw 'HFM demo secrets unavailable'
}
$state=Join-Path $env:APPDATA 'MetaQuotes/Terminal/Common/Files/V57_P1_state_XAUUSD_EXNESS_p1-restart-isolated.csv'
$events=Join-Path $env:APPDATA 'MetaQuotes/Terminal/Common/Files/V57_P1_persist_events_XAUUSD_EXNESS_p1-restart-isolated.csv'
Remove-Item $state,$events -Force -ErrorAction SilentlyContinue
$ini=Join-Path $env:RUNNER_TEMP 'v57-p1-restart.ini'
$report=Join-Path $mt5 'v57-p1-restart.htm'
$phaseReports=@()
try{
 foreach($phase in @(@{name='first';from='2025.03.10';to='2025.03.12'},
                     @{name='second';from='2025.03.12';to='2025.03.14'})){
  Remove-Item $report -Force -ErrorAction SilentlyContinue
  $cfg=@"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=HFMarketsGlobal-Demo4
KeepPrivate=0
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
[Tester]
Expert=V57_P1_Restart_Driver.ex5
Symbol=XAUUSD_EXNESS
Period=M15
Model=4
Optimization=0
FromDate=$($phase.from)
ToDate=$($phase.to)
Deposit=10000
Currency=USD
Leverage=1000
Report=v57-p1-restart.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
  Set-Content $ini $cfg -Encoding Unicode
  $proc=Start-Process $terminal -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(25)
  while(-not $proc.HasExited -and (Get-Date) -lt $deadline){Start-Sleep -Seconds 10;$proc.Refresh()}
  if(-not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue;throw 'Tester timeout'}
  if(!(Test-Path $report) -or (Get-Item $report).Length -lt 1000){throw 'Missing restart tester report'}
  if(!(Test-Path $state)){throw 'P1 persistent checkpoint file not written'}
  $parts=(Get-Content $state -TotalCount 1) -split ','
  if($parts.Count -lt 10 -or $parts[0] -ne 'V57P1_STATE_1'){throw 'Malformed state header'}
  $resumed=[int]$parts[9]
  if($phase.name -eq 'first' -and $resumed -ne 0){throw 'First session unexpectedly resumed state'}
  if($phase.name -eq 'second' -and $resumed -lt 1){throw 'Second session failed to restore checkpoint'}
  $phaseReports+=@{phase=$phase.name;resume_count=$resumed;start=$phase.from;end=$phase.to;report=$true}
  Write-Host "P1_RESTART phase=$($phase.name) resume_count=$resumed"
 }
 $result=[ordered]@{status='P1_STATE_RECOVERY_VALIDATED_ON_TWO_SEQUENTIAL_TESTER_SESSIONS'
   symbol='XAUUSD_EXNESS';phases=$phaseReports;read_only=$true;execution_profit_verified=$false}
 $result|ConvertTo-Json -Depth 5|Set-Content (Join-Path $out 'restart-status.json') -Encoding UTF8
}finally{
 Remove-Item $ini,$report -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
