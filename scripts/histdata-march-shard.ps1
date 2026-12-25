param([Parameter(Mandatory=$true)][ValidateSet('build','restore')][string]$Mode)
$ErrorActionPreference='Stop'
$expected=$env:HISTDATA_SNAPSHOT_SHA256
if($expected -notmatch '^[a-f0-9]{64}$'){throw 'Authoritative HistData snapshot SHA missing'}
if($env:GITHUB_ACTIONS -ne 'true'){throw 'Only on isolated GitHub Actions runner'}
if(-not $env:MT5_HOME){throw 'MT5_HOME missing'}
$root=Join-Path $env:MT5_HOME 'bases'
$custom=Join-Path $root 'Custom'
$work=Join-Path $env:GITHUB_WORKSPACE '.cache\histdata-march-shard'
$zip=Join-Path $work 'march-2025-plus-feb.zip'
$manifest=Join-Path $work 'manifest.json'
$relative=@(
 'history/XAUUSD_HISTDATA/2025.hcc',
 'ticks/XAUUSD_HISTDATA/202502.tkc',
 'ticks/XAUUSD_HISTDATA/202503.tkc',
 'ticks/XAUUSD_HISTDATA/ticks.dat'
)
New-Item -ItemType Directory -Path $work -Force|Out-Null
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
if($Mode -eq 'build'){
 if(-not (Test-Path $custom -PathType Container)){throw 'Full verified snapshot not restored'}
 Remove-Item -LiteralPath $zip,$manifest -Force -ErrorAction SilentlyContinue
 $archive=[System.IO.Compression.ZipFile]::Open($zip,[System.IO.Compression.ZipArchiveMode]::Create)
 try{
   foreach($entry in $relative){
     $source=Join-Path $custom ($entry -replace '/','\')
     if(-not (Test-Path $source -PathType Leaf) -or (Get-Item $source).Length -le 0){throw "Missing required native shard component $entry"}
     [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
       $archive,$source,"Custom/$entry",
       [System.IO.Compression.CompressionLevel]::Optimal)|Out-Null
   }
 }finally{$archive.Dispose()}
 $sha=(Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
 [ordered]@{
   schema=1
   source_sha256=$expected
   shard_sha256=$sha
   period='2025-03'
   prior_month='2025-02'
   files=$relative
   original_snapshot_preserved=$true
 }|ConvertTo-Json -Depth 5|Set-Content $manifest -Encoding UTF8
 Write-Host "HISTDATA_SHARD_BUILT files=$($relative.Count) bytes=$((Get-Item $zip).Length) sha256_verified=true"
 return
}
if(-not (Test-Path $manifest -PathType Leaf) -or -not (Test-Path $zip -PathType Leaf)){throw 'March shard cache incomplete'}
$m=Get-Content $manifest -Raw|ConvertFrom-Json
$files=@($m.files)
if($m.schema -ne 1 -or $m.source_sha256 -cne $expected -or
   $m.period -ne '2025-03' -or $files.Count -ne $relative.Count -or
   $m.shard_sha256 -notmatch '^[a-f0-9]{64}$'){throw 'March shard manifest invalid'}
for($i=0;$i -lt $relative.Count;$i++){if($files[$i] -cne $relative[$i]){throw 'Unexpected shard contents'}}
if((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant() -cne $m.shard_sha256){throw 'Shard SHA256 mismatch'}
$archive=[System.IO.Compression.ZipFile]::OpenRead($zip)
try{
 $paths=@($archive.Entries|ForEach-Object{$_.FullName})
 if($paths.Count -ne $relative.Count){throw 'Unexpected number of cached native files'}
 foreach($p in $paths){if($p -notin @($relative|ForEach-Object{"Custom/$_"})){throw 'Unrecognized shard ZIP entry'}}
}finally{$archive.Dispose()}
if(Test-Path $custom){
 $quarantine=Join-Path $env:RUNNER_TEMP 'histdata-preexisting-custom'
 if(Test-Path $quarantine){throw 'Quarantine already exists'}
 Move-Item $custom $quarantine
}
Expand-Archive -LiteralPath $zip -DestinationPath $root -Force
foreach($r in $relative){if(-not (Test-Path (Join-Path $custom ($r -replace '/','\')))){throw "Restored shard missing $r"}}
'HISTDATA_RESTORE_MODE=verified-month-shard' >> $env:GITHUB_ENV
Write-Host "HISTDATA_SHARD_RESTORED files=$($relative.Count) source_sha256_matched=true"
