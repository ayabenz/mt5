param(
    [Parameter(Mandatory=$true)][ValidateSet('backup')][string]$Mode
)
$ErrorActionPreference = 'Stop'
# Only the allowlisted HFM DEMO XAUUSD market archive files are transferred.
# No terminal profiles, accounts, broker credentials, journals or tester reports.
if ($env:MT5_SYMBOL -notmatch '^XAUUSD[A-Za-z0-9._#-]*$') { throw 'Unexpected symbol' }
if ([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)) { throw 'RCLONE_CONFIG_B64 missing' }
$folderId = '1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$server = 'HFMarketsGlobal-Demo4'
$cache = Join-Path $env:GITHUB_WORKSPACE 'market-data-cache'
$reportDir = Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Path $reportDir -Force | Out-Null
$reportPath = Join-Path $reportDir 'gdrive-market-backup.json'
$conf = Join-Path $env:RUNNER_TEMP 'rclone-backup.conf'
$symbol = $env:MT5_SYMBOL
$summary = [ordered]@{
    status = 'started'
    broker = 'HFM Demo'
    symbol = $symbol
    source = 'allowlisted_market_data_cache'
    tick_provenance = 'not_verified'
    real_tick_coverage = 'not_verified'
    requested_month = $env:MT5_ARCHIVE_PROBE_MONTH
    files_verified = 0
    bytes_verified = [long]0
    files = @()
}
try {
    [IO.File]::WriteAllBytes($conf,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
    $env:RCLONE_CONFIG = $conf
    & rclone listremotes | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'rclone configuration invalid' }
    $allowed = @('.tkc','.hcc','.hc')
    $allFiles = [Collections.Generic.List[object]]::new()
    foreach ($prefix in @('bases','tester-bases')) {
        foreach ($kind in @('ticks','history')) {
            $root = Join-Path $cache (Join-Path $prefix (Join-Path $server (Join-Path $kind $symbol)))
            if (-not (Test-Path -LiteralPath $root -PathType Container)) { continue }
            $rootResolved = (Resolve-Path -LiteralPath $root).Path
            foreach ($file in (Get-ChildItem -LiteralPath $root -Recurse -File -ErrorAction Stop)) {
                if ($allowed -notcontains $file.Extension.ToLowerInvariant()) { continue }
                if ($file.Length -le 0) { continue }
                if ($env:MT5_ARCHIVE_PROBE_MONTH) {
                    if ($env:MT5_ARCHIVE_PROBE_MONTH -notmatch '^202[3-6](0[1-9]|1[0-2])
                }
                if (($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
                $relative = $file.FullName.Substring($cache.Length).TrimStart('\','/')
                $relative = $relative.Replace('\','/')
                $expectedPath = '^(bases|tester-bases)/HFMarketsGlobal-Demo4/(ticks|history)/' + [regex]::Escape($symbol) + '/.+[.](tkc|hcc|hc)$'
                if ($relative -notmatch $expectedPath) { throw 'Unexpected market archive path' }
                $allFiles.Add([pscustomobject]@{ File=$file; Relative=$relative })
            }
        }
    }
    if ($allFiles.Count -eq 0) {
        $summary.status = 'no_archives'
        Write-Host 'No staged XAUUSD tick/bar archive files found. Backup skipped.'
    } else {
        foreach ($entry in $allFiles) {
            $local = $entry.File.FullName
            $relative = $entry.Relative
            $remote = "hfm-drive:HFM-Demo4/$symbol/market-data-cache/$relative"
            $expected = (Get-FileHash -LiteralPath $local -Algorithm SHA256).Hash.ToLowerInvariant()
            # Use immutable semantics. An existing changed archive is not silently overwritten.
            & rclone copyto $local $remote --drive-root-folder-id $folderId --immutable --retries 2 --low-level-retries 2 --timeout 90s --log-level ERROR
            if ($LASTEXITCODE -ne 0) { throw 'Drive copy failed or archive differs from immutable backup' }
            $testCopy = Join-Path $env:RUNNER_TEMP ('archive-verify-'+[guid]::NewGuid().ToString('N')+'.bin')
            try {
                & rclone copyto $remote $testCopy --drive-root-folder-id $folderId --retries 2 --low-level-retries 2 --timeout 90s --log-level ERROR
                if ($LASTEXITCODE -ne 0) { throw 'Drive readback failed' }
                $actual = (Get-FileHash -LiteralPath $testCopy -Algorithm SHA256).Hash.ToLowerInvariant()
                if ($actual -ne $expected) { throw 'Drive archive SHA256 mismatch' }
            } finally {
                Remove-Item -LiteralPath $testCopy -Force -ErrorAction SilentlyContinue
            }
            $summary.files_verified++
            $summary.bytes_verified = [long]$summary.bytes_verified + [long]$entry.File.Length
            $summary.files += [ordered]@{ path=$relative; bytes=[long]$entry.File.Length; sha256=$expected }
            Write-Host "Verified market archive $($summary.files_verified)/$($allFiles.Count), size=$([math]::Round($entry.File.Length/1MB,1)) MiB"
        }
        $summary.status = 'backup_verified'
        Write-Host "Drive backup verified: $($summary.files_verified) archive files; $([math]::Round($summary.bytes_verified/1MB,1)) MiB"
    }
} catch {
    $summary.status = 'failed'
    throw
} finally {
    $summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $reportPath -Encoding utf8
    Remove-Item -LiteralPath $conf -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
) { throw 'Invalid archive probe month' }
                    if ($kind -ne 'ticks' -or $file.Name -ne ($env:MT5_ARCHIVE_PROBE_MONTH + '.tkc')) { continue }
                }
                if (($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
                $relative = $file.FullName.Substring($cache.Length).TrimStart('\','/')
                $relative = $relative.Replace('\','/')
                $expectedPath = '^(bases|tester-bases)/HFMarketsGlobal-Demo4/(ticks|history)/' + [regex]::Escape($symbol) + '/.+[.](tkc|hcc|hc)$'
                if ($relative -notmatch $expectedPath) { throw 'Unexpected market archive path' }
                $allFiles.Add([pscustomobject]@{ File=$file; Relative=$relative })
            }
        }
    }
    if ($allFiles.Count -eq 0) {
        $summary.status = 'no_archives'
        Write-Host 'No staged XAUUSD tick/bar archive files found. Backup skipped.'
    } else {
        foreach ($entry in $allFiles) {
            $local = $entry.File.FullName
            $relative = $entry.Relative
            $remote = "hfm-drive:HFM-Demo4/$symbol/market-data-cache/$relative"
            $expected = (Get-FileHash -LiteralPath $local -Algorithm SHA256).Hash.ToLowerInvariant()
            # Use immutable semantics. An existing changed archive is not silently overwritten.
            & rclone copyto $local $remote --drive-root-folder-id $folderId --immutable --retries 2 --low-level-retries 2 --timeout 90s --log-level ERROR
            if ($LASTEXITCODE -ne 0) { throw 'Drive copy failed or archive differs from immutable backup' }
            $testCopy = Join-Path $env:RUNNER_TEMP ('archive-verify-'+[guid]::NewGuid().ToString('N')+'.bin')
            try {
                & rclone copyto $remote $testCopy --drive-root-folder-id $folderId --retries 2 --low-level-retries 2 --timeout 90s --log-level ERROR
                if ($LASTEXITCODE -ne 0) { throw 'Drive readback failed' }
                $actual = (Get-FileHash -LiteralPath $testCopy -Algorithm SHA256).Hash.ToLowerInvariant()
                if ($actual -ne $expected) { throw 'Drive archive SHA256 mismatch' }
            } finally {
                Remove-Item -LiteralPath $testCopy -Force -ErrorAction SilentlyContinue
            }
            $summary.files_verified++
            $summary.bytes_verified = [long]$summary.bytes_verified + [long]$entry.File.Length
            $summary.files += [ordered]@{ path=$relative; bytes=[long]$entry.File.Length; sha256=$expected }
            Write-Host "Verified market archive $($summary.files_verified)/$($allFiles.Count), size=$([math]::Round($entry.File.Length/1MB,1)) MiB"
        }
        $summary.status = 'backup_verified'
        Write-Host "Drive backup verified: $($summary.files_verified) archive files; $([math]::Round($summary.bytes_verified/1MB,1)) MiB"
    }
} catch {
    $summary.status = 'failed'
    throw
} finally {
    $summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $reportPath -Encoding utf8
    Remove-Item -LiteralPath $conf -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
