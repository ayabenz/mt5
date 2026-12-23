param(
 [Parameter(Mandatory=$true)][ValidateSet('save','restore')][string]$Mode,
 [string]$Month='202609',
 [long]$MaxBytes=83886080
)
$ErrorActionPreference='Stop'
$server='HFMarketsGlobal-Demo4';$symbol='XAUUSD'
$root='1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
$remote='hfm-drive:HFM-Demo4/XAUUSD/one-month-resume-test'
if($Month -notin @('202608','202609')){throw 'Restricted to August/September 2026 proof'}
if($MaxBytes -le 0 -or $MaxBytes -gt 83886080){throw '80 MiB hard cap exceeded'}
if(-not $env:MT5_HOME -or -not (Test-Path $env:MT5_HOME)){throw 'MT5_HOME missing'}
if([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)){throw 'Drive credentials missing'}
$terminal=Join-Path $env:MT5_HOME 'terminal64.exe'
if(@(Get-Process terminal64 -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $terminal}).Count -gt 0){throw 'MT5 must be stopped before manipulating cache'}
$target=Join-Path $env:MT5_HOME "bases\$server\ticks\$symbol\$Month.tkc"
$dir=Join-Path $env:RUNNER_TEMP 'hfm-one-month-check'
$config=Join-Path $dir 'rclone.conf'
$manifest=Join-Path $dir 'manifest.json'
New-Item -ItemType Directory -Path $dir -Force|Out-Null
try{
 [IO.File]::WriteAllBytes($config,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
 $env:RCLONE_CONFIG=$config
 if($Mode -eq 'save'){
   if(-not (Test-Path $target -PathType Leaf)){throw "No local $Month.tkc file; no evidence to upload"}
   $file=Get-Item $target
   if($file.Length -le 0 -or $file.Length -gt $MaxBytes){throw "Unsafe archive size: $($file.Length) bytes, hard limit $MaxBytes"}
   $sha=(Get-FileHash $target -Algorithm SHA256).Hash.ToLowerInvariant()
   $archive="$remote/objects/$sha.tkc"
   & rclone copyto $target $archive --drive-root-folder-id $root --immutable --retries 2 --log-level ERROR
   if($LASTEXITCODE -ne 0){throw 'Immutable archive upload failed'}
   $localReadback=Join-Path $dir 'readback.tkc'
   & rclone copyto $archive $localReadback --drive-root-folder-id $root --retries 2 --log-level ERROR
   if($LASTEXITCODE -ne 0){throw 'Readback failed'}
   if((Get-FileHash $localReadback -Algorithm SHA256).Hash.ToLowerInvariant() -cne $sha){throw 'Readback mismatch'}
   [ordered]@{schema=1;server=$server;symbol=$symbol;month=$Month;name="$Month.tkc";sha256=$sha;bytes=$file.Length;source='HFM Demo4 native MT5 tick archive'} |
      ConvertTo-Json | Set-Content -LiteralPath $manifest -Encoding UTF8
   & rclone copyto $manifest "$remote/manifest-$Month.json" --drive-root-folder-id $root --retries 2 --log-level ERROR
   if($LASTEXITCODE -ne 0){throw 'Manifest upload failed'}
   Write-Host "HFM_ONE_MONTH_CACHE_SAVED month=$Month bytes=$($file.Length) sha256_readback=true"
 }else{
   & rclone copyto "$remote/manifest-$Month.json" $manifest --drive-root-folder-id $root --retries 2 --log-level ERROR
   if($LASTEXITCODE -ne 0){throw 'Manifest not published'}
   $m=Get-Content $manifest -Raw|ConvertFrom-Json
   if($m.schema -ne 1 -or $m.server -cne $server -or $m.symbol -cne $symbol -or $m.month -cne $Month -or
       $m.name -cne "$Month.tkc" -or $m.sha256 -notmatch '^[a-f0-9]{64}$' -or
       [long]$m.bytes -le 0 -or [long]$m.bytes -gt $MaxBytes){throw 'Invalid manifest metadata'}
   New-Item -ItemType Directory -Path (Split-Path $target -Parent) -Force|Out-Null
   $download=Join-Path $dir 'restored.tkc'
   & rclone copyto "$remote/objects/$($m.sha256).tkc" $download --drive-root-folder-id $root --retries 2 --log-level ERROR
   if($LASTEXITCODE -ne 0){throw 'Restoration failed'}
   if((Get-Item $download).Length -ne [long]$m.bytes -or
      (Get-FileHash $download -Algorithm SHA256).Hash.ToLowerInvariant() -cne $m.sha256){throw 'Restored archive checksum or length mismatch'}
   Copy-Item $download $target -Force
   Write-Host "HFM_ONE_MONTH_CACHE_RESTORED month=$Month bytes=$($m.bytes) sha256_verified=true"
 }
 $global:LASTEXITCODE=0
}finally{
 Remove-Item -LiteralPath $config -Force -ErrorAction SilentlyContinue
 Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
