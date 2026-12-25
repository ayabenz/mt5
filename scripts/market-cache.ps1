param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('restore','stage')]
    [string]$Mode
)
$ErrorActionPreference = 'Stop'
# Cache ONLY broker tick/bar data. Never cache terminals, accounts, config, logs, login files or reports.
# Stage is invoked after terminal exits. Stable-size verification prevents copying active/partial files.
$terminalHome = $env:MT5_HOME
if ([string]::IsNullOrWhiteSpace($terminalHome)) {
    if ($Mode -eq 'stage') { 'ready=false' >> $env:GITHUB_OUTPUT; Write-Host 'MT5_HOME unavailable: skip market cache staging'; exit 0 }
    throw 'MT5_HOME missing'
}
$cache = Join-Path $env:GITHUB_WORKSPACE 'market-data-cache'
$server = 'HFMarketsGlobal-Demo4'
$symbol = $env:MT5_SYMBOL
if ($symbol -notmatch '^XAUUSD[A-Za-z0-9._#-]*$') { throw 'Unexpected symbol' }
$extensions = @('.tkc','.hcc','.hc')
# MT5 portable data directories; copy ONLY *.tkc tick archives and *.hcc/*.hc bar archives
# within the exact configured DEMO server and gold symbol path.
$roots = @(
    @{ Prefix='bases'; Target=(Join-Path $terminalHome 'bases') },
    @{ Prefix='tester-bases'; Target=(Join-Path $terminalHome 'Tester\bases') }
)
$maxBytes = 2GB
$bytes = [long]0
$count = 0
foreach ($root in $roots) {
    $srcBase = if ($Mode -eq 'restore') { Join-Path $cache $root.Prefix } else { $root.Target }
    $destBase = if ($Mode -eq 'restore') { $root.Target } else { Join-Path $cache $root.Prefix }
    $serverDir = Join-Path $srcBase $server
    if (!(Test-Path -LiteralPath $serverDir -PathType Container)) { continue }
    foreach ($kind in @('ticks','history')) {
        $dataDir = Join-Path (Join-Path $serverDir $kind) $symbol
        if (!(Test-Path -LiteralPath $dataDir -PathType Container)) { continue }
        $files = @(Get-ChildItem -LiteralPath $dataDir -File -Recurse -ErrorAction Stop |
            Where-Object { $extensions -contains $_.Extension.ToLowerInvariant() } |
            Sort-Object LastWriteTimeUtc -Descending)
        foreach ($file in $files) {
            if ($file.Length -le 0) { continue }
            if ($Mode -eq 'stage') {
                # Historical test may finish within one minute of archive creation.
                # Recency is NOT an integrity signal. Check stable length and no active MT5 writer.
                if (@(Get-Process -Name terminal64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq (Join-Path $terminalHome 'terminal64.exe') }).Count -gt 0) {
                    throw 'Refusing to stage while MT5 terminal is running'
                }
                $sizeBefore = $file.Length
                Start-Sleep -Milliseconds 350
                $current = Get-Item -LiteralPath $file.FullName -ErrorAction SilentlyContinue
                if (!$current -or $current.Length -ne $sizeBefore -or $current.Length -le 0) { continue }
            }
            if (($bytes + $file.Length) -gt $maxBytes) { continue }
            $relative = $file.FullName.Substring($srcBase.Length).TrimStart('\')
            $destination = Join-Path $destBase $relative
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
            Copy-Item -LiteralPath $file.FullName -Destination $destination -Force
            if ((Get-Item -LiteralPath $destination).Length -ne $file.Length) {
                Remove-Item -LiteralPath $destination -Force -ErrorAction SilentlyContinue
                throw 'Market archive copy size mismatch'
            }
            $bytes += $file.Length
            $count++
        }
    }
}
Write-Host "Market data ${Mode}: $count files, $([math]::Round($bytes/1MB,1)) MiB; market archives only."
if ($Mode -eq 'stage' -and $count -gt 0) {
    "ready=true" >> $env:GITHUB_OUTPUT
} elseif ($Mode -eq 'stage') {
    "ready=false" >> $env:GITHUB_OUTPUT
}
