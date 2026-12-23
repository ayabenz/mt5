$ErrorActionPreference = 'Stop'
# Ephemeral GitHub-hosted runner. HFM DEMO only, technical-only training backtest.
$homePath = $env:MT5_HOME
$login = $env:HFM_DEMO_LOGIN
$password = $env:HFM_DEMO_PASSWORD
$server = 'HFMarketsGlobal-Demo4'
if ([string]::IsNullOrWhiteSpace($homePath) -or !(Test-Path (Join-Path $homePath 'terminal64.exe'))) { throw 'MT5_HOME missing or terminal64.exe not found' }
if ($login -notmatch '^\d{4,20}$') { throw 'HFM_DEMO_LOGIN secret missing or invalid' }
if ([string]::IsNullOrWhiteSpace($password)) { throw 'HFM_DEMO_PASSWORD secret missing' }
if ($server -notmatch '(?i)demo') { throw 'Refusing a non-demo server' }
$symbol = $env:MT5_SYMBOL
if ($symbol -notmatch '^XAUUSD[A-Za-z0-9._#-]*$') { throw 'MT5_SYMBOL must be an exact XAUUSD HFM symbol' }
$depositRaw = $env:MT5_DEPOSIT_IDR
if ($depositRaw -notmatch '^\d{1,12}$') { throw 'MT5_DEPOSIT_IDR must be a positive IDR integer' }
$depositIdr = [long]::Parse($depositRaw, [Globalization.CultureInfo]::InvariantCulture)
if ($depositIdr -lt 100000 -or $depositIdr -gt 1000000000000) { throw 'Deposit out of allowed range' }
$currency = 'IDR'
$leverage = 1000
$stage = $env:MT5_TEST_STAGE
$windows = @{
    diagnostic = @{ From='2025.03.03'; To='2025.03.04'; TimeoutMinutes=5; Model=1 }
    smoke = @{ From='2025.03.03'; To='2025.03.09'; TimeoutMinutes=12; Model=4 }
    month = @{ From='2025.03.01'; To='2025.03.31'; TimeoutMinutes=30; Model=4 }
    archive_probe = @{ From='2023.01.01'; To='2023.01.31'; TimeoutMinutes=15; Model=4 }
    training = @{ From='2023.01.01'; To='2025.04.30'; TimeoutMinutes=45; Model=4 }
}
if (!$windows.ContainsKey($stage)) { throw 'MT5_TEST_STAGE must be diagnostic, smoke, month, archive_probe, or training; validation and holdout remain locked' }
$from = $windows[$stage].From
$to = $windows[$stage].To
$maxDurationMinutes = $windows[$stage].TimeoutMinutes
if ($stage -eq 'archive_probe') {
    $month = $env:MT5_ARCHIVE_PROBE_MONTH
    if ($month -notmatch '^20(2[3-6])(0[1-9]|1[0-2])$model = $windows[$stage].Model
$terminal = Join-Path $homePath 'terminal64.exe'
$expert = Join-Path $homePath 'MQL5\Experts\XAUUSD_Scalper_V1.ex5'
if (!(Test-Path $expert)) { throw 'Compiled expert not found' }
$profiles = Join-Path $homePath 'MQL5\Profiles\Tester'
New-Item -ItemType Directory -Force $profiles | Out-Null
Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\technical.set') (Join-Path $profiles 'technical.set') -Force
$cfg = Join-Path $env:RUNNER_TEMP 'mt5-hfm-demo-test.ini'
$reportName = "hfm-$stage.htm"
$report = Join-Path $homePath $reportName
Remove-Item $report -ErrorAction SilentlyContinue
try {
    # Do not print this transient config: it contains demo credentials.
    $body = @"
[Common]
Login=$login
Password=$password
Server=$server
[Experts]
AllowLiveTrading=0
[Tester]
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=technical.set
Symbol=$symbol
Period=M5
Model=$model
Optimization=0
FromDate=$from
ToDate=$to
Deposit=$depositIdr
Currency=$currency
Leverage=$leverage
Report=$reportName
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
    Set-Content -LiteralPath $cfg -Value $body -Encoding Unicode
    $p = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"' + $cfg + '"') -PassThru
    # Observe market archive growth only; no account logs, paths, or credentials printed.
    $watchRoots = @(
        (Join-Path $homePath "bases\\$server\\ticks\\$symbol"),
        (Join-Path $homePath "bases\\$server\\history\\$symbol"),
        (Join-Path $homePath "Tester\\bases\\$server\\ticks\\$symbol"),
        (Join-Path $homePath "Tester\\bases\\$server\\history\\$symbol")
    )
    function Get-MarketArchiveSize {
        param([string[]]$Paths)
        [long]$sum=0
        [int]$count=0
        foreach ($root in $Paths) {
            if (!(Test-Path -LiteralPath $root -PathType Container)) { continue }
            try {
                foreach ($file in (Get-ChildItem -LiteralPath $root -File -Recurse -ErrorAction Stop)) {
                    if ($file.Extension -in @('.tkc','.hcc','.hc')) { $sum += $file.Length; $count++ }
                }
            } catch {
                Write-Host 'Market data scan temporarily unavailable; tester remains active.'
            }
        }
        return @{ Bytes=$sum; Count=$count }
    }
    # Safe structural inventory: count archive files only, no names or raw terminal data in public logs.
    foreach ($parent in @((Join-Path $homePath 'bases'), (Join-Path $homePath 'Tester\bases'))) {
        if (!(Test-Path -LiteralPath $parent -PathType Container)) { continue }
        $serverFolders = @(Get-ChildItem -LiteralPath $parent -Directory -ErrorAction SilentlyContinue)
        $demoFolders = @($serverFolders | Where-Object {$_.Name -eq $server})
        Write-Host "Market archive layout: demo_server_directory_present=$($demoFolders.Count -gt 0); server_directory_count=$($serverFolders.Count)"
    }
    $previousArchiveSize = (Get-MarketArchiveSize -Paths $watchRoots).Bytes
    Write-Host "Market download monitor: initial_archive_MiB=$([math]::Round($previousArchiveSize/1MB,1)); total_download_size_unknown=true"
    $deadline = (Get-Date).AddMinutes($maxDurationMinutes)
    $previousCpuSeconds = 0.0
    $idleChecks = 0
    $lastCheck = Get-Date
    while (!$p.HasExited) {
        if ((Get-Date) -ge $deadline) {
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
            & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
            $finalMarket = Get-MarketArchiveSize -Paths $watchRoots
            Write-Host "Final observed archive: files=$($finalMarket.Count) total_MiB=$([math]::Round($finalMarket.Bytes/1MB,2)); download_bytes_not_directly_measured=true"
            throw "Strategy Tester timed out on stage $stage after $maxDurationMinutes minutes"
        }
        Start-Sleep -Seconds 20
        $p.Refresh()
        $elapsed = [math]::Round(((Get-Date) - $lastCheck).TotalSeconds)
        if ($elapsed -ge 40) {
            $lastCheck = Get-Date
            Write-Host "Tester heartbeat: stage=$stage; process_running=$(!$p.HasExited); elapsed=$([math]::Round(((Get-Date)-$p.StartTime).TotalMinutes,1)) minutes (not proof of tick progress)"
            $market = Get-MarketArchiveSize -Paths $watchRoots
            $deltaBytes = $market.Bytes - $previousArchiveSize
            Write-Host "Market archive progress: files=$($market.Count); total_MiB=$([math]::Round($market.Bytes/1MB,1)); change_MiB=$([math]::Round($deltaBytes/1MB,1)); percent=unknown"
            $previousArchiveSize = $market.Bytes
            $p.Refresh()
            $cpuSeconds = if ($p.HasExited) { $previousCpuSeconds } else { $p.TotalProcessorTime.TotalSeconds }
            $cpuDelta = [math]::Round($cpuSeconds - $previousCpuSeconds,1)
            $previousCpuSeconds = $cpuSeconds
            Write-Host "Tester activity: cpu_delta_seconds=$cpuDelta; no_pct_or_tick_progress_claimed=true"
            if ($stage -eq 'diagnostic' -and $cpuDelta -lt 0.1 -and $deltaBytes -eq 0) { $idleChecks++ } else { $idleChecks=0 }
            if ($stage -eq 'diagnostic' -and $idleChecks -ge 4) {
                Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
                throw 'Diagnostic watchdog stopped inactive terminal: CPU and observed archives unchanged across four checks'
            }
        }
    }
    $finalMarket = Get-MarketArchiveSize -Paths $watchRoots
    Write-Host "Final observed archive: files=$($finalMarket.Count) total_MiB=$([math]::Round($finalMarket.Bytes/1MB,2)); download_bytes_not_directly_measured=true"
    Write-Host "MT5 diagnostic: terminal_exited=$($p.HasExited); exit_code=$($p.ExitCode); stage=$stage; report_present=$(Test-Path -LiteralPath $report)"
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
    # Private tester journals are scanned locally. Publish only fixed integer counters.
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/extract-ea-counters.ps1') -TerminalHome $homePath -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output/ea-filter-counters.json')
    if (!(Test-Path $report) -or (Get-Item $report).Length -lt 1000) {
        throw 'HFM demo tester report missing/incomplete. Inspect redacted MT5 diagnostic category counts; no raw account logs are uploaded.'
    }
    # Parse from ephemeral raw report before finally removes it. Only allowlisted,
    # non-sensitive aggregate labels are written to the published JSON.
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $report -Stage $stage -Symbol $symbol -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output/tester-metrics.json')
    Write-Host 'MT5 generated a tester report; safe aggregate extraction attempted. Tick provenance and strategy quality remain unverified. Raw report is never uploaded.'
    $out = Join-Path $env:GITHUB_WORKSPACE 'output'
    New-Item -ItemType Directory -Force $out | Out-Null
    [ordered]@{
        status='report_generated_not_validated'
        server='HFM Demo'
        symbol=$symbol
        period='training'
        stage=$stage
        account_currency=$currency
        simulated_initial_deposit_idr=$depositIdr
        leverage=$leverage
        from=$from
        to=$to
        model= $(if($model -eq 1){'M1_OHLC_diagnostic_not_for_performance'}else{'real_ticks_requested_not_verified'})
        news_filter='NOT VALIDATED - technical-only historical test'
        report_uploaded=$false
    } | ConvertTo-Json | Set-Content (Join-Path $out 'training-status.json') -Encoding UTF8
} finally {
    Remove-Item $cfg -Force -ErrorAction SilentlyContinue
    Remove-Item $report -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\HFM_DEMO_PASSWORD,Env:\HFM_DEMO_LOGIN -ErrorAction SilentlyContinue
}
) { throw 'Invalid archive month; allowed Jan 2023 - Dec 2026' }
    $start = [datetime]::ParseExact($month,'yyyyMM',[Globalization.CultureInfo]::InvariantCulture)
    $end = $start.AddMonths(1).AddDays(-1)
    $utcNow = [datetime]::UtcNow
    # Only request dates up to today; broker time may differ around day boundaries.
    if ($end -gt $utcNow.Date) { $end = $utcNow.Date }
    if ($start -gt $end) { throw 'Requested future month' }
    $from = $start.ToString('yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
    $to = $end.ToString('yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
    Write-Host "Archive acquisition date range: month=$month from=$from to=$to; tick provenance not yet verified."
}
$model = $windows[$stage].Model
$terminal = Join-Path $homePath 'terminal64.exe'
$expert = Join-Path $homePath 'MQL5\Experts\XAUUSD_Scalper_V1.ex5'
if (!(Test-Path $expert)) { throw 'Compiled expert not found' }
$profiles = Join-Path $homePath 'MQL5\Profiles\Tester'
New-Item -ItemType Directory -Force $profiles | Out-Null
Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\technical.set') (Join-Path $profiles 'technical.set') -Force
$cfg = Join-Path $env:RUNNER_TEMP 'mt5-hfm-demo-test.ini'
$reportName = "hfm-$stage.htm"
$report = Join-Path $homePath $reportName
Remove-Item $report -ErrorAction SilentlyContinue
try {
    # Do not print this transient config: it contains demo credentials.
    $body = @"
[Common]
Login=$login
Password=$password
Server=$server
[Experts]
AllowLiveTrading=0
[Tester]
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=technical.set
Symbol=$symbol
Period=M5
Model=$model
Optimization=0
FromDate=$from
ToDate=$to
Deposit=$depositIdr
Currency=$currency
Leverage=$leverage
Report=$reportName
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
    Set-Content -LiteralPath $cfg -Value $body -Encoding Unicode
    $p = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"' + $cfg + '"') -PassThru
    # Observe market archive growth only; no account logs, paths, or credentials printed.
    $watchRoots = @(
        (Join-Path $homePath "bases\\$server\\ticks\\$symbol"),
        (Join-Path $homePath "bases\\$server\\history\\$symbol"),
        (Join-Path $homePath "Tester\\bases\\$server\\ticks\\$symbol"),
        (Join-Path $homePath "Tester\\bases\\$server\\history\\$symbol")
    )
    function Get-MarketArchiveSize {
        param([string[]]$Paths)
        [long]$sum=0
        [int]$count=0
        foreach ($root in $Paths) {
            if (!(Test-Path -LiteralPath $root -PathType Container)) { continue }
            try {
                foreach ($file in (Get-ChildItem -LiteralPath $root -File -Recurse -ErrorAction Stop)) {
                    if ($file.Extension -in @('.tkc','.hcc','.hc')) { $sum += $file.Length; $count++ }
                }
            } catch {
                Write-Host 'Market data scan temporarily unavailable; tester remains active.'
            }
        }
        return @{ Bytes=$sum; Count=$count }
    }
    # Safe structural inventory: count archive files only, no names or raw terminal data in public logs.
    foreach ($parent in @((Join-Path $homePath 'bases'), (Join-Path $homePath 'Tester\bases'))) {
        if (!(Test-Path -LiteralPath $parent -PathType Container)) { continue }
        $serverFolders = @(Get-ChildItem -LiteralPath $parent -Directory -ErrorAction SilentlyContinue)
        $demoFolders = @($serverFolders | Where-Object {$_.Name -eq $server})
        Write-Host "Market archive layout: demo_server_directory_present=$($demoFolders.Count -gt 0); server_directory_count=$($serverFolders.Count)"
    }
    $previousArchiveSize = (Get-MarketArchiveSize -Paths $watchRoots).Bytes
    Write-Host "Market download monitor: initial_archive_MiB=$([math]::Round($previousArchiveSize/1MB,1)); total_download_size_unknown=true"
    $deadline = (Get-Date).AddMinutes($maxDurationMinutes)
    $previousCpuSeconds = 0.0
    $idleChecks = 0
    $lastCheck = Get-Date
    while (!$p.HasExited) {
        if ((Get-Date) -ge $deadline) {
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
            & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
            $finalMarket = Get-MarketArchiveSize -Paths $watchRoots
            Write-Host "Final observed archive: files=$($finalMarket.Count) total_MiB=$([math]::Round($finalMarket.Bytes/1MB,2)); download_bytes_not_directly_measured=true"
            throw "Strategy Tester timed out on stage $stage after $maxDurationMinutes minutes"
        }
        Start-Sleep -Seconds 20
        $p.Refresh()
        $elapsed = [math]::Round(((Get-Date) - $lastCheck).TotalSeconds)
        if ($elapsed -ge 40) {
            $lastCheck = Get-Date
            Write-Host "Tester heartbeat: stage=$stage; process_running=$(!$p.HasExited); elapsed=$([math]::Round(((Get-Date)-$p.StartTime).TotalMinutes,1)) minutes (not proof of tick progress)"
            $market = Get-MarketArchiveSize -Paths $watchRoots
            $deltaBytes = $market.Bytes - $previousArchiveSize
            Write-Host "Market archive progress: files=$($market.Count); total_MiB=$([math]::Round($market.Bytes/1MB,1)); change_MiB=$([math]::Round($deltaBytes/1MB,1)); percent=unknown"
            $previousArchiveSize = $market.Bytes
            $p.Refresh()
            $cpuSeconds = if ($p.HasExited) { $previousCpuSeconds } else { $p.TotalProcessorTime.TotalSeconds }
            $cpuDelta = [math]::Round($cpuSeconds - $previousCpuSeconds,1)
            $previousCpuSeconds = $cpuSeconds
            Write-Host "Tester activity: cpu_delta_seconds=$cpuDelta; no_pct_or_tick_progress_claimed=true"
            if ($stage -eq 'diagnostic' -and $cpuDelta -lt 0.1 -and $deltaBytes -eq 0) { $idleChecks++ } else { $idleChecks=0 }
            if ($stage -eq 'diagnostic' -and $idleChecks -ge 4) {
                Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
                throw 'Diagnostic watchdog stopped inactive terminal: CPU and observed archives unchanged across four checks'
            }
        }
    }
    $finalMarket = Get-MarketArchiveSize -Paths $watchRoots
    Write-Host "Final observed archive: files=$($finalMarket.Count) total_MiB=$([math]::Round($finalMarket.Bytes/1MB,2)); download_bytes_not_directly_measured=true"
    Write-Host "MT5 diagnostic: terminal_exited=$($p.HasExited); exit_code=$($p.ExitCode); stage=$stage; report_present=$(Test-Path -LiteralPath $report)"
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
    # Private tester journals are scanned locally. Publish only fixed integer counters.
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/extract-ea-counters.ps1') -TerminalHome $homePath -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output/ea-filter-counters.json')
    if (!(Test-Path $report) -or (Get-Item $report).Length -lt 1000) {
        throw 'HFM demo tester report missing/incomplete. Inspect redacted MT5 diagnostic category counts; no raw account logs are uploaded.'
    }
    # Parse from ephemeral raw report before finally removes it. Only allowlisted,
    # non-sensitive aggregate labels are written to the published JSON.
    & (Join-Path $env:GITHUB_WORKSPACE 'scripts/parse-tester-report.ps1') -ReportPath $report -Stage $stage -Symbol $symbol -OutPath (Join-Path $env:GITHUB_WORKSPACE 'output/tester-metrics.json')
    Write-Host 'MT5 generated a tester report; safe aggregate extraction attempted. Tick provenance and strategy quality remain unverified. Raw report is never uploaded.'
    $out = Join-Path $env:GITHUB_WORKSPACE 'output'
    New-Item -ItemType Directory -Force $out | Out-Null
    [ordered]@{
        status='report_generated_not_validated'
        server='HFM Demo'
        symbol=$symbol
        period='training'
        stage=$stage
        account_currency=$currency
        simulated_initial_deposit_idr=$depositIdr
        leverage=$leverage
        from=$from
        to=$to
        model= $(if($model -eq 1){'M1_OHLC_diagnostic_not_for_performance'}else{'real_ticks_requested_not_verified'})
        news_filter='NOT VALIDATED - technical-only historical test'
        report_uploaded=$false
    } | ConvertTo-Json | Set-Content (Join-Path $out 'training-status.json') -Encoding UTF8
} finally {
    Remove-Item $cfg -Force -ErrorAction SilentlyContinue
    Remove-Item $report -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\HFM_DEMO_PASSWORD,Env:\HFM_DEMO_LOGIN -ErrorAction SilentlyContinue
}
