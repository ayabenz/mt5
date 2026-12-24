param(
 [Parameter(Mandatory=$true)][ValidateSet('build','restore')][string]$Mode,
 [Parameter(Mandatory=$true)][ValidatePattern('^20\d{2}\.\d{2}\.\d{2}$')][string]$FromDate,
 [Parameter(Mandatory=$true)][ValidatePattern('^20\d{2}\.\d{2}\.\d{2}$')][string]$ToDate
)
$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true' -or -not $env:MT5_HOME){throw 'Isolated MT5 CI only'}
$sha=$env:HISTDATA_SNAPSHOT_SHA256
if($sha -notmatch '^[a-f0-9]{64}$'){throw 'Missing authoritative native snapshot SHA256'}
$start=[datetime]::ParseExact($FromDate,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
$end=[datetime]::ParseExact($ToDate,'yyyy.MM.dd',[Globalization.CultureInfo]::InvariantCulture)
if($start -gt $end -or $start -lt [datetime]'2023-01-01' -or $end -gt [datetime]'2026-11-30'){throw 'Out of supported archived date range'}
# At most 12 calendar months per run; do not accidentally restore all history.
$startMonth=[datetime]::new($start.Year,$start.Month,1)
$endMonth=[datetime]::new($end.Year,$end.Month,1)
$count=($end.Year-$start.Year)*12+$end.Month-$start.Month+1
if($count -gt 12){throw 'Maximum 12 months per shard; split longer backtests'}
# One prior month tick warmup for M15/H1/ATR/EMA; full training validation may
# still need additional warmup verification for arbitrary strategy parameters.
$warmup=$startMonth.AddMonths(-1)
$root=Join-Path $env:MT5_HOME 'bases'
$custom=Join-Path $root 'Custom'
$work=Join-Path $env:GITHUB_WORKSPACE '.cache\histdata-range-shard'
$zip=Join-Path $work 'native-range.zip'
$manifest=Join-Path $work 'manifest.json'
$files=[Collections.Generic.List[string]]::new()
$files.Add('ticks/XAUUSD_HISTDATA/ticks.dat')
$cursor=$warmup
while($cursor -le $endMonth){
 # Jan 2023 requires Dec 2022 warmup not available in 2023-2026 archive.
 if($cursor -lt [datetime]'2023-01-01'){
  throw 'Warmup month not archived (2022-12); cannot certify Jan 2023 shard'
 }
 $files.Add(('ticks/XAUUSD_HISTDATA/{0}.tkc' -f $cursor.ToString('yyyyMM')))
 $cursor=$cursor.AddMonths(1)
}
$year=$warmup.Year
while($year -le $end.Year){
 $files.Add(("history/XAUUSD_HISTDATA/$year.hcc"))
 $year++
}
$relative=@($files | Sort-Object -Unique)
New-Item -ItemType Directory -Force $work|Out-Null
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
if($Mode -eq 'build'){
 if(-not (Test-Path $custom -PathType Container)){throw 'Verified full snapshot missing; cannot build shard'}
 Remove-Item -LiteralPath $zip,$manifest -Force -ErrorAction SilentlyContinue
 $z=[IO.Compression.ZipFile]::Open($zip,[IO.Compression.ZipArchiveMode]::Create)
 try {
  foreach($p in $relative){
   $source=Join-Path $custom ($p -replace '/','\')
   if(-not (Test-Path $source -PathType Leaf) -or (Get-Item $source).Length -le 0){throw "Missing required history $p"}
   [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z,$source,"Custom/$p",[IO.Compression.CompressionLevel]::Optimal)|Out-Null
  }
 }finally{$z.Dispose()}
 $hash=(Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant()
 [ordered]@{
  schema=2;source_sha256=$sha;shard_sha256=$hash
  from_date=$FromDate;to_date=$ToDate
  warmup_month=$warmup.ToString('yyyyMM')
  files=$relative
  original_snapshot_preserved=$true
 }|ConvertTo-Json -Depth 6|Set-Content $manifest -Encoding utf8
 Write-Host "HISTDATA_RANGE_BUILT from=$FromDate to=$ToDate files=$($relative.Count) bytes=$((Get-Item $zip).Length)"
 $global:LASTEXITCODE=0;return
}
if(-not (Test-Path $zip -PathType Leaf) -or -not (Test-Path $manifest -PathType Leaf)){throw 'Range shard cache incomplete'}
$m=Get-Content $manifest -Raw|ConvertFrom-Json
if($m.schema -ne 2 -or $m.source_sha256 -cne $sha -or
 $m.shard_sha256 -notmatch '^[a-f0-9]{64}$' -or
 $m.from_date -cne $FromDate -or $m.to_date -cne $ToDate -or
 $m.warmup_month -cne $warmup.ToString('yyyyMM')){throw 'Untrusted cache manifest'}
$got=@($m.files)
if($got.Count -ne $relative.Count){throw 'Cache file count mismatch'}
for($i=0;$i -lt $relative.Count;$i++){if($got[$i] -cne $relative[$i]){throw 'Cache file list mismatch'}}
if((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -cne $m.shard_sha256){throw 'Cache payload hash mismatch'}
$z=[IO.Compression.ZipFile]::OpenRead($zip)
try{
 $entries=@($z.Entries|ForEach-Object {$_.FullName})
 if($entries.Count -ne $relative.Count){throw 'Unexpected zip entry count'}
 foreach($e in $entries){if($e -notin @($relative|ForEach-Object{"Custom/$_"})){throw 'Unrecognized zip path'}}
}finally{$z.Dispose()}
if(Test-Path $custom){
 $q=Join-Path $env:RUNNER_TEMP 'histdata-before-range-restore'
 if(Test-Path $q){throw 'Unexpected quarantine already populated'}
 Move-Item $custom $q
}
Expand-Archive $zip -DestinationPath $root -Force
foreach($p in $relative){
 if(-not (Test-Path -LiteralPath (Join-Path $custom ($p -replace '/','\')) -PathType Leaf)){throw "Restored file missing: $p"}
}
'HISTDATA_RESTORE_MODE=verified-range-shard' >> $env:GITHUB_ENV
Write-Host "HISTDATA_RANGE_RESTORED files=$($relative.Count) from=$FromDate to=$ToDate source_sha256_matched=true"
$global:LASTEXITCODE=0
