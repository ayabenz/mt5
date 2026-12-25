param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('check','backup')]
    [string]$Mode
)
$ErrorActionPreference = 'Stop'
$month = $env:MT5_ARCHIVE_PROBE_MONTH
if ($month -notmatch '^202[3-6](0[1-9]|1[0-2])$') { throw 'Invalid monthly checkpoint YYYYMM' }
if ($env:MT5_SYMBOL -ne 'XAUUSD') { throw 'Only XAUUSD is allowed' }
if ([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)) { throw 'Google Drive secret unavailable' }
$folderId = '1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$remoteRoot = "hfm-drive:HFM-Demo4/XAUUSD/monthly/$month"
$manifestRemote = "$remoteRoot/manifest.json"
$directory = Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Force -Path $directory | Out-Null
$report = Join-Path $directory 'monthly-backup-status.json'
$checkpointReport = Join-Path $directory 'monthly-checkpoint-status.json'
$configFile = Join-Path $env:RUNNER_TEMP 'rclone-backfill.conf'
$localManifest = Join-Path $env:RUNNER_TEMP 'monthly-manifest.json'
$readBack = Join-Path $env:RUNNER_TEMP 'monthly-manifest-readback.json'
$state = [ordered]@{
    month = $month
    status = 'not_started'
    verified_files = 0
    verified_bytes = [long]0
    tick_provenance_verified = $false
    full_month_coverage_verified = $false
}
try {
    [IO.File]::WriteAllBytes($configFile,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
    $env:RCLONE_CONFIG = $configFile
    $remotes = @(rclone listremotes)
    if ($LASTEXITCODE -ne 0 -or $remotes -notcontains 'hfm-drive:') { throw 'Expected hfm-drive remote missing' }
    if ($Mode -eq 'check') {
        $complete = $false
        $jakartaMonth = [datetime]::UtcNow.AddHours(7).ToString('yyyyMM')
        # Do not skip the active month; its broker tick archive may still grow.
        if ($month -ne $jakartaMonth) {
            & rclone copyto $manifestRemote $localManifest --drive-root-folder-id $folderId --retries 1 --low-level-retries 1 --timeout 40s --log-level CRITICAL 2>$null
            if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $localManifest)) {
                try {
                    $manifest = Get-Content -LiteralPath $localManifest -Raw | ConvertFrom-Json
                    $entries = @($manifest.files)
                    if ($manifest.month -eq $month -and $manifest.status -eq 'backup_verified' -and $entries.Count -gt 0) {
                        $listingJson = (& rclone lsjson $remoteRoot --recursive --files-only --drive-root-folder-id $folderId --retries 1 --low-level-retries 1 --timeout 40s --log-level CRITICAL | Out-String)
                        if ($LASTEXITCODE -eq 0) {
                            $listing = @(ConvertFrom-Json -InputObject $listingJson)
                            $complete = $true
                            foreach ($entry in $entries) {
                                if ($entry.path -notmatch '^(bases|tester-bases)/[a-f0-9]{64}[.]tkc$') { $complete=$false; break }
                                if ($entry.sha256 -notmatch '^[a-f0-9]{64}$') { $complete=$false; break }
                                if ($entry.path -ne (($entry.path.Split('/')[0])+'/'+$entry.sha256+'.tkc')) { $complete=$false; break }
                                $matches = @($listing | Where-Object { $_.Path -ceq $entry.path -and [long]$_.Size -eq [long]$entry.bytes })
                                if ($matches.Count -ne 1) { $complete=$false; break }
                            }
                        }
                    }
                } catch {
                    $complete = $false
                }
            }
        }
        $state.status = if ($complete) { 'completed_checkpoint_verified' } else { 'acquisition_required' }
        $state.verified_files = if ($complete) { @($manifest.files).Count } else { 0 }
        $state | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $checkpointReport -Encoding utf8
        ("complete="+$complete.ToString().ToLowerInvariant()) >> $env:GITHUB_OUTPUT
        Write-Host "Drive checkpoint: month=$month; completed=$complete; current_month_recheck=$($month -eq $jakartaMonth)"
    }
    else {
        $stage = Join-Path $env:GITHUB_WORKSPACE 'market-data-cache'
        $files = @()
        foreach ($prefix in @('bases','tester-bases')) {
            $file = Join-Path $stage ($prefix+'\HFMarketsGlobal-Demo4\ticks\XAUUSD\'+$month+'.tkc')
            if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { continue }
            $item = Get-Item -LiteralPath $file
            if ($item.Length -le 0 -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
            if ($item.Length -gt 2GB) { throw 'Archive exceeds 2 GiB bound' }
            $sha = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
            $relative = "$prefix/$sha.tkc"
            $target = "$remoteRoot/$relative"
            & rclone copyto $file $target --drive-root-folder-id $folderId --immutable --retries 2 --low-level-retries 2 --timeout 90s --log-level ERROR
            if ($LASTEXITCODE -ne 0) { throw 'Immutable content-addressed upload failed' }
            $download = Join-Path $env:RUNNER_TEMP ('tick-verify-'+[guid]::NewGuid().ToString('N')+'.tkc')
            try {
                & rclone copyto $target $download --drive-root-folder-id $folderId --retries 2 --low-level-retries 2 --timeout 90s --log-level ERROR
                if ($LASTEXITCODE -ne 0) { throw 'Tick archive readback failed' }
                if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash.ToLowerInvariant() -cne $sha) {
                    throw 'Tick archive SHA256 does not match readback'
                }
            } finally {
                Remove-Item -LiteralPath $download -Force -ErrorAction SilentlyContinue
            }
            $files += [ordered]@{ path=$relative; sha256=$sha; bytes=[long]$item.Length }
            $state.verified_files++
            $state.verified_bytes = [long]$state.verified_bytes + [long]$item.Length
            Write-Host "SHA256-verified monthly archive: month=$month source=$prefix bytes=$($item.Length)"
        }
        if ($files.Count -eq 0) {
            $state.status = 'no_monthly_tick_archive'
            Write-Host "Month=$month no .tkc archive found. No completion checkpoint written; future retries remain possible."
        } else {
            $acquisitionStatus = 'not_reported'
            $acquisitionFile = Join-Path $directory 'monthly-acquisition.json'
            if (Test-Path -LiteralPath $acquisitionFile) {
                $acquisition = Get-Content -LiteralPath $acquisitionFile -Raw | ConvertFrom-Json
                $acquisitionStatus = [string]$acquisition.status
            }
            $manifest = [ordered]@{
                schema_version = 1
                status = 'backup_verified'
                month = $month
                broker = 'HFMarketsGlobal-Demo4'
                symbol = 'XAUUSD'
                created_utc = [datetime]::UtcNow.ToString('o')
                github_run_id = $env:GITHUB_RUN_ID
                acquisition_status = $acquisitionStatus
                archive_integrity = 'sha256_readback_verified'
                tick_provenance_verified = $false
                full_month_coverage_verified = $false
                files = $files
            }
            $manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $localManifest -Encoding utf8
            # The manifest is committed only after all file readbacks are verified.
            & rclone copyto $localManifest $manifestRemote --drive-root-folder-id $folderId --retries 2 --low-level-retries 2 --timeout 40s --log-level ERROR
            if ($LASTEXITCODE -ne 0) { throw 'Month checkpoint manifest upload failed' }
            & rclone copyto $manifestRemote $readBack --drive-root-folder-id $folderId --retries 2 --low-level-retries 2 --timeout 40s --log-level ERROR
            if ($LASTEXITCODE -ne 0) { throw 'Month checkpoint manifest download failed' }
            if ((Get-FileHash -LiteralPath $localManifest -Algorithm SHA256).Hash -cne (Get-FileHash -LiteralPath $readBack -Algorithm SHA256).Hash) {
                throw 'Month checkpoint SHA256 mismatch'
            }
            $state.status = 'backup_verified'
            Write-Host "Durable Google Drive month checkpoint: $month files=$($files.Count) bytes=$($state.verified_bytes)"
        }
        $state | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $report -Encoding utf8
    }
} catch {
    $state.status = 'failed'
    $targetReport = if ($Mode -eq 'check') { $checkpointReport } else { $report }
    $state | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $targetReport -Encoding utf8
    throw
} finally {
    Remove-Item -LiteralPath $configFile,$localManifest,$readBack -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}

# A missing month manifest is an expected resume miss, not a failed job.
if ($Mode -eq 'check') { exit 0 }
