$ErrorActionPreference = 'Stop'
$month = $env:MT5_ARCHIVE_PROBE_MONTH
$symbol = $env:MT5_SYMBOL
$terminalHome = $env:MT5_HOME
if ($month -notmatch '^202[3-6](0[1-9]|1[0-2])$' -or $symbol -ne 'XAUUSD') { throw 'Invalid monthly XAUUSD staging request' }
if ([string]::IsNullOrWhiteSpace($terminalHome) -or -not (Test-Path (Join-Path $terminalHome 'terminal64.exe'))) { throw 'HFM MT5 terminal missing' }
if (@(Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq (Join-Path $terminalHome 'terminal64.exe') }).Count -gt 0) {
    throw 'Refusing to stage tick archive while HFM MT5 is running'
}
$staged = Join-Path $env:GITHUB_WORKSPACE 'market-data-cache'
$fileCount = 0
[long]$bytes = 0
foreach ($root in @(
    @{ Type='bases'; Home=(Join-Path $terminalHome 'bases') },
    @{ Type='tester-bases'; Home=(Join-Path $terminalHome 'Tester\bases') }
)) {
    $source = Join-Path $root.Home ('HFMarketsGlobal-Demo4\ticks\XAUUSD\'+$month+'.tkc')
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { continue }
    $info = Get-Item -LiteralPath $source
    if ($info.Length -le 0 -or ($info.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
    $before = [long]$info.Length
    Start-Sleep -Milliseconds 500
    if ((Get-Item -LiteralPath $source).Length -ne $before) { throw 'Tick archive is changing; refusing to stage' }
    if (($bytes + $before) -gt 2GB) { throw 'Monthly archive staging exceeds 2 GiB safety bound' }
    $relative = $root.Type + '\HFMarketsGlobal-Demo4\ticks\XAUUSD\' + $month + '.tkc'
    $target = Join-Path $staged $relative
    New-Item -ItemType Directory -Force -Path (Split-Path $target -Parent) | Out-Null
    Copy-Item -LiteralPath $source -Destination $target -Force
    if ((Get-Item -LiteralPath $target).Length -ne $before) { throw 'Staged archive size mismatch' }
    $actual = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
    $expected = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    if ($actual -ne $expected) { throw 'Staged archive SHA256 mismatch' }
    $bytes += $before
    $fileCount++
}
"ready=$($fileCount -gt 0)".ToLowerInvariant() >> $env:GITHUB_OUTPUT
Write-Host "Staged XAUUSD month=$month; files=$fileCount; bytes=$bytes; provenance and completeness unverified."
