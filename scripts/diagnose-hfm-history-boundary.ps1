$ErrorActionPreference = 'Stop'
$terminalHome = $env:MT5_HOME
if ([string]::IsNullOrWhiteSpace($terminalHome) -or -not (Test-Path (Join-Path $terminalHome 'terminal64.exe'))) { throw 'HFM terminal unavailable' }
if ($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)) { throw 'Demo credentials unavailable' }
$output = Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Force -Path $output | Out-Null
$src = Join-Path $terminalHome 'MQL5\Scripts\HFM_History_Boundary_Diagnostic.mq5'
$ex5 = [IO.Path]::ChangeExtension($src,'.ex5')
$compileLog = Join-Path $env:RUNNER_TEMP 'hfm-boundary-compile.log'
$cfg = Join-Path $env:RUNNER_TEMP 'hfm-boundary.ini'
$csv = Join-Path $terminalHome 'MQL5\Files\hfm-history-boundary.csv'
$process = $null
try {
    New-Item -ItemType Directory -Path (Split-Path $src -Parent) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $env:GITHUB_WORKSPACE 'src\HFM_History_Boundary_Diagnostic.mq5') -Destination $src -Force
    Remove-Item -LiteralPath $ex5,$compileLog,$csv -Force -ErrorAction SilentlyContinue
    $editor = Join-Path $terminalHome 'metaeditor64.exe'
    $compiler = Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$src+'" /log:"'+$compileLog+'"') -PassThru
    if (-not $compiler.WaitForExit(180000)) {
        Stop-Process -Id $compiler.Id -Force -ErrorAction SilentlyContinue
        throw 'Boundary diagnostic compiler timeout'
    }
    if (-not (Test-Path -LiteralPath $compileLog)) { throw 'Diagnostic compile log unavailable' }
    $logText = Get-Content -LiteralPath $compileLog -Raw
    if (-not (Test-Path -LiteralPath $ex5) -or $logText -notmatch '(?i)\b0 errors?\b') {
        throw 'Diagnostic compile failed; no compiler success evidence'
    }
    Write-Host 'Boundary diagnostic MQL5 compilation successful (0 errors).'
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
Script=HFM_History_Boundary_Diagnostic
Symbol=XAUUSD
Period=M1
ShutdownTerminal=1
"@
    Set-Content -LiteralPath $cfg -Value $ini -Encoding Unicode
    $process = Start-Process -FilePath (Join-Path $terminalHome 'terminal64.exe') -ArgumentList ('/portable /config:"'+$cfg+'"') -PassThru
    if (-not $process.WaitForExit(1200000)) {
        Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
        throw 'HFM boundary scan exceeded 20-minute cap'
    }
    if (-not (Test-Path -LiteralPath $csv)) { throw 'Diagnostic script produced no report; cannot assume broker history unavailable' }
    $lines = @(Get-Content -LiteralPath $csv)
    if ($lines.Count -lt 4) { throw 'Diagnostic report has insufficient rows' }
    if (-not (@($lines | Where-Object { $_ -match '^SUMMARY,' }).Count -eq 1)) { throw 'History metadata summary unavailable' }
    $rawFile = Join-Path $output 'hfm-history-boundary.csv'
    Copy-Item -LiteralPath $csv -Destination $rawFile -Force
    $dayRows = @($lines | Where-Object { $_ -match '^DAY,' })
    $positive = @($dayRows | Where-Object { [int]($_.Split(',')[2]) -gt 0 })
    $bars = @($dayRows | Where-Object { [int]($_.Split(',')[6]) -gt 0 })
    $problem = @($dayRows | Where-Object { [int]($_.Split(',')[3]) -ne 0 -or [int]($_.Split(',')[7]) -ne 0 })
    $firstTick = $positive | ForEach-Object { [long]($_.Split(',')[4]) } | Sort-Object | Select-Object -First 1
    [ordered]@{
        requested_date_range = '2026-05-18 to 2026-07-03 plus 2025-03-03 control'
        broker = 'HFMarketsGlobal-Demo4'
        symbol = 'XAUUSD'
        checked_days = $dayRows.Count
        days_with_ticks = $positive.Count
        days_with_m1 = $bars.Count
        days_with_nonzero_api_error = $problem.Count
        earliest_observed_tick_ms = if ($firstTick) { $firstTick } else { $null }
        coverage_complete = $false
        server_retention_limit_confirmed = $false
        csv_artifact = 'hfm-history-boundary.csv'
    } | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $output 'hfm-history-boundary-summary.json') -Encoding utf8
    Write-Host "HFM boundary scan: days=$($dayRows.Count) with_ticks=$($positive.Count) with_M1=$($bars.Count) API_errors=$($problem.Count); completeness_unverified"
} finally {
    if ($process -and -not $process.HasExited) {
        Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
    }
    Remove-Item -LiteralPath $cfg,$csv,$compileLog -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
