$ErrorActionPreference='Stop'
$terminalHome=$env:MT5_HOME
if(-not $terminalHome -or -not (Test-Path (Join-Path $terminalHome 'terminal64.exe'))){throw 'MT5 terminal missing'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'Demo credentials missing'}
$work=$env:RUNNER_TEMP
$terminal=Join-Path $terminalHome 'terminal64.exe'
$editor=Join-Path $terminalHome 'metaeditor64.exe'
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics/Exness_Snapshot_Audit.mq5'
$dest=Join-Path $terminalHome 'MQL5/Scripts/Exness_Snapshot_Audit.mq5'
$compiled=[IO.Path]::ChangeExtension($dest,'.ex5')
$log=Join-Path $work 'exness-audit-compile.log'
$csv=Join-Path $terminalHome 'MQL5/Files/exness-snapshot-audit.csv'
$ini=Join-Path $work 'exness-audit.ini'
$testIni=Join-Path $work 'exness-smoke-tester.ini'
$report=Join-Path $terminalHome 'exness-smoke.htm'
$out=Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Force -Path $out,(Split-Path $dest -Parent) | Out-Null
$proc=$null
try {
  Copy-Item $src $dest -Force
  Remove-Item $compiled,$log,$csv,$report -Force -ErrorAction SilentlyContinue
  $cp=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$log+'"') -PassThru
  if(-not $cp.WaitForExit(180000)){throw 'Audit MQL5 compilation timeout'}
  if(-not (Test-Path $compiled) -or -not (Test-Path $log) -or (Get-Content $log -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'Audit MQL5 compile did not succeed'}
  $iniText=@"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=HFMarketsGlobal-Demo4
KeepPrivate=0
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
[StartUp]
Script=Exness_Snapshot_Audit
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
  Set-Content $ini $iniText -Encoding Unicode
  $proc=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$ini+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(45)
  while(-not $proc.HasExited -and (Get-Date) -lt $deadline){Start-Sleep -Seconds 10;$proc.Refresh()}
  if(-not $proc.HasExited){throw 'Daily native tick scan timed out'}
  if(-not (Test-Path $csv)){throw 'Audit report missing: custom symbol not registered or script did not run'}
  $days=@(Import-Csv -LiteralPath $csv)
  if($days.Count -ne 727){throw "Expected 727 UTC daily rows 2025-01-01 to 2026-12-28, got $($days.Count)"}
  if(@($days|Where-Object {$_.date -eq 'NOT_REGISTERED'}).Count){throw 'Exness symbol failed registration'}
  $bad=@($days|Where-Object {[int]$_.invalid_quote -ne 0 -or [long]$_.ticks -lt 0 -or ([int]$_.err -ne 0 -and [long]$_.ticks -eq 0)})
  if($bad.Count){throw "Tick audit encountered $($bad.Count) invalid days"}
  $totals=@($days|Group-Object {$_.date.Substring(0,7)}|ForEach-Object{
    $group=$_.Group
    $sum=($group|Measure-Object -Property ticks -Sum).Sum
    $nonzero=@($group|Where-Object {[long]$_.ticks -gt 0}).Count
    $miss=@($group|Where-Object {[long]$_.ticks -eq 0 -and [int]$_.weekday -ge 1 -and [int]$_.weekday -le 5}).Count
    $missingDays=@($group|Where-Object {[long]$_.ticks -eq 0 -and [int]$_.weekday -ge 1 -and [int]$_.weekday -le 5}|ForEach-Object {$_.date})
    [pscustomobject]@{month=$_.Name; ticks=[long]$sum; days_with_ticks=$nonzero; empty_weekdays=$miss; missing_weekday_dates=$missingDays; first_tick=$group.Where({[long]$_.ticks -gt 0})[0].first_msc;last_tick=$group.Where({[long]$_.ticks -gt 0})[-1].last_msc}
  }|Sort-Object month)
  if($totals.Count -ne 24){throw "Expected 24 month groups, got $($totals.Count)"}
  # Exact observed source-to-MT5 import/readback totals from successful Actions runs.
  # July: 856082 original + 1647973 late-July append + 1657480 missing mid-July full days.
  $expected=@{
    '2025.01'=4587443; '2025.02'=5126024; '2025.03'=4385357
    '2025.04'=7237148; '2025.05'=6547697; '2025.06'=4928319
    '2025.07'=4161535; '2025.08'=3619594; '2025.09'=5232883
    '2025.10'=12491166; '2025.11'=8106671; '2025.12'=8971105
    '2026.01'=13431248; '2026.02'=8007912; '2026.03'=12360568
    '2026.04'=6875952; '2026.05'=6023835; '2026.06'=8038573
    '2026.07'=6739207; '2026.08'=6493208; '2026.09'=6593803
    '2026.10'=5914197; '2026.11'=8400900; '2026.12'=6829310
  }
  $mismatch=@($totals | Where-Object {
    -not $expected.ContainsKey($_.month) -or [long]$expected[$_.month] -ne $_.ticks
  })
  if($mismatch.Count){throw "Restored daily counts differ from original verified monthly source imports in $($mismatch.Count) months"}
  Write-Host 'EXNESS_SOURCE_COUNT_RECONCILE 24_months_match_import_readback=true total=171103655'
  $issues=@()
  foreach($m in $totals){
     if($m.ticks -le 0){$issues+="No ticks: $($m.month)"}
     if($m.empty_weekdays -gt 3){$issues+="Suspicious $($m.empty_weekdays) empty weekdays in $($m.month)"}
  }
  $audit=[ordered]@{
    symbol='XAUUSD_EXNESS'
    period='2025-01-01 to 2026-12-28 UTC'
    day_count=$days.Count
    month_count=$totals.Count
    months=$totals
    empty_weekday_counts_are_flags_not_proof_of_missing_data=$true
    december_2026_source_is_partial=$true
    december_2026_last_date='2026-12-28'
    total_ticks=[long](($totals|Measure-Object -Property ticks -Sum).Sum)
    all_month_tick_counts_equal_prior_source_import_readback=$true
    anomalies=$issues
    read_only_custom_symbol_scan=$true
  }
  $audit|ConvertTo-Json -Depth 8|Set-Content (Join-Path $out 'exness-daily-audit.json') -Encoding UTF8
  Write-Host "EXNESS_NATIVE_AUDIT months=$($totals.Count) ticks=$($audit.total_ticks) flagged_months=$($issues.Count)"
  if($issues.Count){Write-Host "EXNESS_AUDIT_WARN suspicious_months=$($issues.Count)";foreach($v in $issues){Write-Host "EXNESS_AUDIT_WARN $v"}}
  if(-not $proc.WaitForExit(30000)){throw 'Preflight terminal did not close normally'}
  if(@(Get-Process terminal64 -ErrorAction SilentlyContinue).Count){throw 'Unexpected running MT5 process before tester'}
  $expert=Join-Path $terminalHome 'MQL5/Experts/XAUUSD_Scalper_V1.ex5'
  if(-not (Test-Path $expert)){throw 'Unchanged EA binary missing after compile'}
  $set=Join-Path $terminalHome 'MQL5/Profiles/Tester/technical.set'
  New-Item -ItemType Directory -Force (Split-Path $set -Parent)|Out-Null
  Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs/technical.set') $set -Force
  $settings=Get-Content $set -Raw
  if($settings -notmatch '(?m)^AllowTesterWithoutNews=true\s*$'){throw 'News tester override not explicitly enabled in technical-only .set'}
  $testText=@"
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
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=technical.set
Symbol=XAUUSD_EXNESS
Period=M5
Model=4
Optimization=0
FromDate=2026.09.14
ToDate=2026.09.18
Deposit=1000000
Currency=IDR
Leverage=1000
Report=exness-smoke.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
  Set-Content $testIni $testText -Encoding Unicode
  $proc=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$testIni+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(22)
  while(-not $proc.HasExited -and (Get-Date) -lt $deadline){Start-Sleep -Seconds 10;$proc.Refresh()}
  if(-not $proc.HasExited){throw 'Exness custom symbol tester exceeded 22 min'}
  $hasReport=(Test-Path $report) -and (Get-Item $report).Length -ge 1000
  $diag=[ordered]@{
    tested_symbol='XAUUSD_EXNESS'
    custom_symbol_daily_audit_passed=$true
    tester_model_requested=4
    tester_window='2026-09-14 through 2026-09-18'
    news_filter='TECHNICAL ONLY: AllowTesterWithoutNews=true'
    report_present=$hasReport
    tester_exit_code=$proc.ExitCode
    tick_source_directly_verified_inside_tester=$false
    source_broker='Exness imported custom history'
    ea='XAUUSD_Scalper_V1 (unchanged)'
    strategy_performance_validated=$false
  }
  $diag|ConvertTo-Json -Depth 5|Set-Content (Join-Path $out 'exness-smoke-status.json') -Encoding UTF8
  Write-Host "EXNESS_TESTER_SMOKE report_present=$hasReport symbol=XAUUSD_EXNESS exit_code=$($proc.ExitCode)"
  if(-not $hasReport){throw 'Strategy Tester did not produce report on Exness custom symbol'}
} finally {
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item $ini,$testIni,$report -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
