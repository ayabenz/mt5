$ErrorActionPreference = 'Stop'
$homePath = $env:MT5_HOME
if ([string]::IsNullOrWhiteSpace($homePath)) { throw 'MT5_HOME missing' }
if ($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$') { throw 'Demo login missing' }
if ([string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)) { throw 'Demo password missing' }
if ($env:MT5_SYMBOL -ne 'XAUUSD') { throw 'Probe restricted to XAUUSD' }
$src = Join-Path $homePath 'MQL5\Scripts\HFM_Tick_Probe_202301.mq5'
$compiled = [IO.Path]::ChangeExtension($src,'.ex5')
$log = Join-Path $env:RUNNER_TEMP 'hfm-tick-probe-compile.log'
New-Item -ItemType Directory -Force -Path (Split-Path $src -Parent) | Out-Null
Copy-Item -LiteralPath (Join-Path $env:GITHUB_WORKSPACE 'src\HFM_Tick_Probe_202301.mq5') -Destination $src -Force
Remove-Item -LiteralPath $compiled,$log -Force -ErrorAction SilentlyContinue
$editor = Join-Path $homePath 'metaeditor64.exe'
$p = Start-Process -FilePath $editor -ArgumentList ("/portable /compile:" + '"' + $src + '" /log:"' + $log + '"') -PassThru
if (-not $p.WaitForExit(180000)) { $p.Kill(); throw 'Tick probe compile timeout' }
if (-not (Test-Path -LiteralPath $log)) { throw 'Tick probe compile log missing' }
$logText = Get-Content -LiteralPath $log -Raw
if (-not (Test-Path -LiteralPath $compiled) -or $logText -notmatch '(?i)\b0 errors?\b') { throw 'Tick probe compilation failed; see private compile log on runner' }
Write-Host 'Read-only MQL5 tick probe compiled successfully.'
# A non-trading script using official [StartUp] Script and ShutdownTerminal=1.
$cfg = Join-Path $env:RUNNER_TEMP 'hfm-tick-probe.ini'
$csv = Join-Path $homePath 'MQL5\Files\HFM_Tick_Probe_202301.csv'
Remove-Item -LiteralPath $csv -Force -ErrorAction SilentlyContinue
$report = Join-Path $env:GITHUB_WORKSPACE 'output\tick-acquisition-status.json'
New-Item -ItemType Directory -Force -Path (Split-Path $report -Parent) | Out-Null
try {
    $ini = @"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=HFMarketsGlobal-Demo4
KeepPrivate=0
[Experts]
AllowLiveTrading=0
[StartUp]
Script=HFM_Tick_Probe_202301
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
    Set-Content -LiteralPath $cfg -Value $ini -Encoding Unicode
    $terminal = Join-Path $homePath 'terminal64.exe'
    $process = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"' + $cfg + '"') -PassThru
    if (-not $process.WaitForExit(480000)) {
        Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
        throw 'Live tick history probe exceeded 8 minute cap'
    }
    if (-not (Test-Path -LiteralPath $csv)) {
        throw 'Startup script did not produce the expected safe summary; no evidence of tick acquisition'
    }
    $lines = @(Get-Content -LiteralPath $csv)
    $match = $lines | Where-Object { $_ -match '20230103' } | Select-Object -First 1
    if (-not $match) { throw 'Script summary missing requested date' }
    $numbers = [regex]::Matches($match,'\d+')
    if ($numbers.Count -lt 3) { throw 'Invalid tick summary' }
    $ticks = [long]::Parse($numbers[1].Value)
    $err = [int]::Parse($numbers[2].Value)
    $status = if ($ticks -gt 0) { 'ticks_returned_unverified' } else { 'no_ticks_returned' }
    [ordered]@{
        status = $status
        date = '2023-01-03'
        symbol = 'XAUUSD'
        requested_source = 'HFM Demo4 via CopyTicksRange'
        returned_ticks = $ticks
        mql5_error_code = $err
        monthly_archive_confirmed = $false
        real_tick_completeness_confirmed = $false
    } | ConvertTo-Json | Set-Content -LiteralPath $report -Encoding utf8
    Write-Host "Direct HFM tick probe completed: status=$status; count=$ticks; MQL5_error=$err; month completeness unverified."
} finally {
    Remove-Item -LiteralPath $cfg,$csv,$log -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
