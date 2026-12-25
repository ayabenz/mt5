$ErrorActionPreference = 'Stop'
$terminalHome = $env:MT5_HOME
$month = $env:MT5_ARCHIVE_PROBE_MONTH
if ($month -notmatch '^202[3-6](0[1-9]|1[0-2])$') { throw 'Invalid backfill YYYYMM' }
if ($env:MT5_SYMBOL -ne 'XAUUSD') { throw 'Only XAUUSD supported' }
if ([string]::IsNullOrWhiteSpace($terminalHome) -or -not (Test-Path (Join-Path $terminalHome 'terminal64.exe'))) { throw 'HFM MT5 missing' }
if ($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)) { throw 'HFM demo secrets missing' }
$out = Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$report = Join-Path $out 'monthly-acquisition.json'
$src = Join-Path $terminalHome 'MQL5\Scripts\HFM_Monthly_Tick_Acquirer.mq5'
$ex5 = [IO.Path]::ChangeExtension($src,'.ex5')
$compilerLog = Join-Path $env:RUNNER_TEMP 'monthly-acquirer-compile.log'
$monthFile = Join-Path $terminalHome 'MQL5\Files\hfm-backfill-month.txt'
$resultFile = Join-Path $terminalHome 'MQL5\Files\hfm-backfill-result.txt'
$iniFile = Join-Path $env:RUNNER_TEMP 'hfm-monthly-backfill.ini'
$terminal = Join-Path $terminalHome 'terminal64.exe'
$proc = $null
try {
    New-Item -ItemType Directory -Force -Path (Split-Path $src -Parent) | Out-Null
    New-Item -ItemType Directory -Force -Path (Split-Path $monthFile -Parent) | Out-Null
    Copy-Item -LiteralPath (Join-Path $env:GITHUB_WORKSPACE 'src\HFM_Monthly_Tick_Acquirer.mq5') -Destination $src -Force
    Remove-Item -LiteralPath $ex5,$compilerLog,$resultFile -Force -ErrorAction SilentlyContinue
    $editor = Join-Path $terminalHome 'metaeditor64.exe'
    $compile = Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$src+'" /log:"'+$compilerLog+'"') -PassThru
    if (-not $compile.WaitForExit(180000)) {
        Stop-Process -Id $compile.Id -Force -ErrorAction SilentlyContinue
        throw 'Monthly acquirer compilation timed out'
    }
    if (-not (Test-Path -LiteralPath $compilerLog)) { throw 'Monthly acquirer compile log missing' }
    $logText = Get-Content -LiteralPath $compilerLog -Raw
    if (-not (Test-Path -LiteralPath $ex5) -or $logText -notmatch '(?i)\b0 errors?\b') {
        throw 'Monthly acquirer failed compilation (private log retained on runner only)'
    }
    Write-Host 'Non-trading monthly MQL5 acquirer compiled: 0 errors.'
    [IO.File]::WriteAllText($monthFile,$month,[Text.UTF8Encoding]::new($false))
    $ini = @"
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
Script=HFM_Monthly_Tick_Acquirer
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
    Set-Content -LiteralPath $iniFile -Value $ini -Encoding Unicode
    $proc = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$iniFile+'"') -PassThru
    if (-not $proc.WaitForExit(1200000)) {
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        throw 'Monthly historical tick sync exceeded the 20-minute safety cap'
    }
    if (-not (Test-Path -LiteralPath $resultFile)) { throw 'MQL5 startup script did not create acquisition summary' }
    $rows = @(Get-Content -LiteralPath $resultFile | Where-Object { $_ -match '^FINAL,' })
    if ($rows.Count -ne 1) { throw 'Monthly acquisition final summary missing' }
    $columns = $rows[0].Split(',')
    if ($columns.Count -ne 9 -or $columns[1] -ne $month) { throw 'Malformed monthly acquisition final summary' }
    $connected = $columns[2] -eq '1'
    $serverOk = $columns[3] -eq '1'
    $symbolOk = $columns[4] -eq '1'
    $days = [int]$columns[5]
    $positive = [int]$columns[6]
    $failures = [int]$columns[7]
    $ticks = [long]$columns[8]
    $status = if (-not $connected -or -not $serverOk -or -not $symbolOk) { 'broker_or_symbol_not_verified' }
        elseif ($failures -gt 0) { 'partial_sync_errors' }
        elseif ($positive -eq 0) { 'no_ticks_observed' }
        else { 'ticks_observed_provenance_unverified' }
    [ordered]@{
        month = $month
        broker = 'HFM Demo4'
        symbol = 'XAUUSD'
        status = $status
        broker_connected = $connected
        expected_demo_server_verified = $serverOk
        symbol_selected = $symbolOk
        days_requested = $days
        days_with_ticks = $positive
        days_with_errors = $failures
        total_ticks_observed = $ticks
        tick_data_provenance_verified = $false
        full_month_coverage_verified = $false
        strategy_backtest_executed = $false
    } | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $report -Encoding utf8
    Write-Host "HFM monthly tick request: month=$month connected=$connected server_ok=$serverOk days=$days positive_days=$positive errors=$failures ticks=$ticks; provenance_unverified=true"
    if (-not $connected -or -not $serverOk -or -not $symbolOk) { throw 'HFM demo server and XAUUSD not verified during tick request' }
} finally {
    if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
    Remove-Item -LiteralPath $iniFile,$monthFile,$resultFile,$compilerLog -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
