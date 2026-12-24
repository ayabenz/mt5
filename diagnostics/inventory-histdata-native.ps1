$ErrorActionPreference='Stop'
if(-not $env:MT5_HOME){throw 'Missing MT5_HOME'}
$root=Join-Path $env:MT5_HOME 'bases\Custom'
if(-not (Test-Path $root -PathType Container)){throw 'Restored native Custom snapshot unavailable'}
$files=@(Get-ChildItem $root -Recurse -File -ErrorAction Stop)
if($files.Count -eq 0){throw 'Empty native history snapshot'}
$summary=@()
foreach($f in $files){
  $rel=$f.FullName.Substring($root.Length).TrimStart('\','/')
  $ym=[regex]::Match($f.Name,'(?<!\d)(20\d{4})(?!\d)')
  $summary+=[pscustomobject][ordered]@{
    relative_path=$rel
    name=$f.Name
    bytes=[long]$f.Length
    month=if($ym.Success){$ym.Groups[1].Value}else{$null}
    extension=$f.Extension.ToLowerInvariant()
  }
}
$byMonth=@($summary | Where-Object {$_.month -ne $null} | Group-Object month | Sort-Object Name |
  ForEach-Object {
    [ordered]@{month=$_.Name;files=$_.Count;bytes=[long](($_.Group|Measure-Object -Property bytes -Sum).Sum)}
  })
$out=Join-Path $env:GITHUB_WORKSPACE 'output\histdata-native-file-inventory.json'
New-Item -ItemType Directory -Path (Split-Path $out -Parent) -Force|Out-Null
[ordered]@{
 source='checksum-verified restored HistData native Custom folder'
 file_count=$files.Count
 recognizable_months=$byMonth
 unnamed_file_count=@($summary|Where-Object{$_.month -eq $null}).Count
 file_layout=$summary
 no_market_data_exported=$true
} | ConvertTo-Json -Depth 7 | Set-Content -LiteralPath $out -Encoding UTF8
Write-Host "HISTDATA_INVENTORY files=$($files.Count) named_months=$($byMonth.Count) unclassified=$(@($summary|Where-Object{$_.month -eq $null}).Count)"
if($byMonth.Count -lt 12){Write-Host 'HISTDATA_SHARD_WARNING Month naming insufficient: do not infer safe monthly restore from paths alone'}
