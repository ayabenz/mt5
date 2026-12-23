param([Parameter(Mandatory=$true)][ValidatePattern('^2026(05|06|07|08|09|10|11)$')][string]$Month)
$ErrorActionPreference='Stop'
$server='HFMarketsGlobal-Demo4'
$root='1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$sourceRemote='hfm-drive:HFM-Demo4/XAUUSD/market-data-cache/bases/HFMarketsGlobal-Demo4/ticks/XAUUSD'
if(-not $env:MT5_HOME){throw 'MT5_HOME missing'}
if([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)){throw 'RCLONE_CONFIG_B64 missing'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'Demo credentials missing'}
$work=Join-Path $env:RUNNER_TEMP "hfm-audit-$Month"
New-Item -ItemType Directory -Path $work -Force|Out-Null
$cfg=Join-Path $work 'rclone.conf'
$terminalHome=$env:MT5_HOME
$target=Join-Path $terminalHome "bases\$server\ticks\XAUUSD\$Month.tkc"
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\HFM_Tick_Coverage_Audit.mq5'
$dest=Join-Path $terminalHome 'MQL5\Experts\HFM_Tick_Coverage_Audit.mq5'
$binary=[IO.Path]::ChangeExtension($dest,'.ex5')
$compilerLog=Join-Path $work 'compile.log'
$terminalIni=Join-Path $work 'hfm-demo.ini'
$csv=Join-Path $env:APPDATA "MetaQuotes\Terminal\Common\Files\hfm-tick-coverage-$Month.csv"
$output=Join-Path $env:GITHUB_WORKSPACE "output\hfm-tick-coverage-$Month.json"
$proc=$null
try{
  [IO.File]::WriteAllBytes($cfg,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
  $env:RCLONE_CONFIG=$cfg
  New-Item -ItemType Directory -Path (Split-Path $target -Parent),(Split-Path $dest -Parent),(Split-Path $output -Parent) -Force|Out-Null
  # The already-archived monthly tick file is the sole data input.
  & rclone copyto "$sourceRemote/$Month.tkc" $target --drive-root-folder-id $root --retries 2 --log-level ERROR
  if($LASTEXITCODE -ne 0){throw "Archived original $Month.tkc unavailable"}
  $original=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
  $originalBytes=(Get-Item -LiteralPath $target).Length
  if($originalBytes -le 0 -or $originalBytes -gt 60000000){throw 'Unexpected source archive size'}
  $ea=[IO.File]::ReadAllText($src)
  $ea=$ea.Replace('input string InpMonth = "202611";',('input string InpMonth = "'+$Month+'";'))
  if(-not $ea.Contains('input string InpMonth = "'+$Month+'";')){throw 'Month injection failed'}
  [IO.File]::WriteAllText($dest,$ea,[Text.UTF8Encoding]::new($false))
  $editor=Join-Path $terminalHome 'metaeditor64.exe'
  $p=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$compilerLog+'"') -PassThru
  if(-not $p.WaitForExit(120000)){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue;throw 'MQL5 compile timed out'}
  if(-not (Test-Path $binary) -or -not (Test-Path $compilerLog)){throw 'MQL5 binary/log missing'}
  if((Get-Content $compilerLog -Raw) -notmatch '(?i)\b0 errors?\b'){throw 'MQL5 compilation errors'}
  Remove-Item -LiteralPath $csv -Force -ErrorAction SilentlyContinue
  $ini=@"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=$server
KeepPrivate=0
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
[StartUp]
Expert=HFM_Tick_Coverage_Audit
Symbol=XAUUSD
Period=M5
"@
  Set-Content -LiteralPath $terminalIni -Value $ini -Encoding Unicode
  $proc=Start-Process -FilePath (Join-Path $terminalHome 'terminal64.exe') -ArgumentList ('/portable /config:"'+$terminalIni+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(6)
  $y=[int]$Month.Substring(0,4);$m=[int]$Month.Substring(4,2)
  $days=[DateTime]::DaysInMonth($y,$m)
  while((Get-Date) -lt $deadline){
    Start-Sleep -Seconds 5
    if(Test-Path $csv){
      try{$rows=@(Import-Csv -LiteralPath $csv -ErrorAction Stop);if($rows.Count -ge $days){break}}catch{}
    }
    $proc.Refresh()
    if($proc.HasExited){break}
  }
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  # MT5 can leave a child process holding a TKC handle after the starter exits.
  # Dedicated one-job-per-runner: stop any remaining terminal64 before hashing.
  Get-Process -Name terminal64 -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
  $rows=@()
  if(-not (Test-Path $csv)){throw 'No MT5 EA daily audit CSV; cannot claim coverage'}
  $rows=@(Import-Csv -LiteralPath $csv)
  $hashAfter=$null
  for($attempt=1;$attempt -le 20;$attempt++){
    try {
      $hashAfter=(Get-FileHash -LiteralPath $target -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
      break
    }catch {
      if($attempt -eq 20){throw 'MT5 retains exclusive TKC lock after terminal shutdown; source SHA256 cannot be verified'}
      Start-Sleep -Seconds 2
    }
  }
  $sourceUnchanged=($original -ceq $hashAfter)
  $valid=($rows.Count -eq $days)
  $allDaily=@()
  foreach($row in $rows){
    $day=[datetime]::ParseExact($row.date,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
    if($day.Year -ne $y -or $day.Month -ne $m){throw 'Audited day belongs to wrong month'}
    $allDaily+= [ordered]@{
       date=$day.ToString('yyyy-MM-dd')
       day_of_week=[int]$row.weekday
       ticks=[long]$row.count
       first_msc=$row.first_msc
       last_msc=$row.last_msc
       error=[int]$row.error
       connected=([int]$row.terminal_connected -eq 1)
    }
  }
  $missing=@($allDaily|Where-Object {$_.day_of_week -ge 1 -and $_.day_of_week -le 5 -and $_.ticks -le 0}|ForEach-Object {$_.date})
  $positive=@($allDaily|Where-Object {$_.ticks -gt 0})
  $errors=@($allDaily|Where-Object {$_.ticks -lt 0 -or $_.error -ne 0})
  $total=($allDaily|Measure-Object -Property ticks -Sum).Sum
  $result=[ordered]@{
     month=$Month
     source='HFM-Demo4 existing native tick archive, Google Drive'
     source_archive_sha256=$original
     source_archive_bytes=$originalBytes
     source_archive_unchanged_after_mt5=$sourceUnchanged
     days_in_month=$days
     audited_days=$rows.Count
     positive_days=$positive.Count
     total_timestamps_returned=$total
     weekday_zero_tick_days=$missing
     errored_days=@($errors|ForEach-Object {$_.date})
     earliest_positive_day=if($positive.Count){$positive[0].date}else{$null}
     latest_positive_day=if($positive.Count){$positive[-1].date}else{$null}
     verified_archive_only=($valid -and $sourceUnchanged)
     caveat='Weekday empty ticks can include holidays. Existing file contents only if sha256 unchanged; network may still service the calls.'
     daily=$allDaily
  }
  $result|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $output -Encoding UTF8
  Write-Host "HFM_COVERAGE month=$Month days=$($rows.Count)/$days positive=$($positive.Count) weekday_empty=$($missing.Count) errors=$($errors.Count) cache_unchanged=$sourceUnchanged total_ticks=$total"
  if(-not $valid){throw "Incomplete MT5 daily audit: $($rows.Count)/$days"}
  if(-not $sourceUnchanged){throw 'MT5 altered local TKC during online query; cannot attribute data purely to archived Drive file'}
  if($errors.Count -gt 0){throw "CopyTicksRange reported $($errors.Count) error days"}
}finally{
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item $cfg,$terminalIni -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64,Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
