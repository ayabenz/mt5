param(
 [Parameter(Mandatory=$true)][string]$TerminalHome,
 [Parameter(Mandatory=$true)][string]$OutPath
)
$ErrorActionPreference='Stop'
$keys=@('day','bars_m1','bars_m5','raw_m1','raw_m5','quality_m1','quality_m5','risk_m1','risk_m5')
$dirs=@((Join-Path $TerminalHome 'Tester\logs'),(Join-Path $TerminalHome 'MQL5\Logs'),(Join-Path $TerminalHome 'logs'))
$tester=Join-Path $TerminalHome 'Tester'
if(Test-Path $tester){
 foreach($d in (Get-ChildItem $tester -Directory -ErrorAction SilentlyContinue|Where-Object {$_.Name -like 'Agent*'}|Select-Object -First 16)){$dirs+=Join-Path $d.FullName 'logs'}
}
$rows=@{};$summaries=@{}
$pattern='XS1_SCAN_DAY_V1'
foreach($k in $keys){$pattern+=';'+$k+'=(\d{1,12})'}
$sumPattern='XS1_SCAN_SUMMARY_V1;days=(\d{1,4});m1_days=(\d{1,4});m5_days=(\d{1,4});raw_days=(\d{1,4});quality_days=(\d{1,4});risk_days=(\d{1,4});orders=0'
foreach($dir in $dirs){
 if(!(Test-Path $dir)){continue}
 foreach($file in @(Get-ChildItem $dir -File -ErrorAction SilentlyContinue|Where-Object {$_.Extension -in @('.log','.txt')}|Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 5)){
  try{
   foreach($line in @(Get-Content $file.FullName -Tail 20000 -ErrorAction Stop)){
    $match=[regex]::Match($line,$pattern)
    if($match.Success){
      $entry=[ordered]@{}
      for($i=0;$i -lt $keys.Count;$i++){$entry[$keys[$i]]=[long]$match.Groups[$i+1].Value}
      if($entry.day -ge 20230101 -and $entry.day -le 20250430){$rows[[string]$entry.day]=$entry}
    }
    $summary=[regex]::Match($line,$sumPattern)
    if($summary.Success){$summaries[$summary.Value]=$true}
   }
  }catch{Write-Host 'Scanner: cannot read one journal.'}
 }
}
if($summaries.Count -ne 1){throw "Scanner summary unavailable or ambiguous; summaries=$($summaries.Count)"}
$summaryText=@($summaries.Keys)[0]
$sm=[regex]::Match($summaryText,$sumPattern)
$expected=[long]$sm.Groups[1].Value
if($rows.Count -ne $expected){throw "Scanner daily rows $($rows.Count) do not equal summary days $expected"}
$sorted=@($rows.Keys|Sort-Object|ForEach-Object {$rows[$_]})
$withRaw=@($sorted|Where-Object {$_.raw_m1+$_.raw_m5 -gt 0}).Count
$withQuality=@($sorted|Where-Object {$_.quality_m1+$_.quality_m5 -gt 0}).Count
$withRisk=@($sorted|Where-Object {$_.risk_m1+$_.risk_m5 -gt 0}).Count
$withM1=@($sorted|Where-Object {$_.raw_m1 -gt 0}).Count
$withM5=@($sorted|Where-Object {$_.raw_m5 -gt 0}).Count
if($withM1 -ne [long]$sm.Groups[2].Value -or $withM5 -ne [long]$sm.Groups[3].Value -or
   $withRaw -ne [long]$sm.Groups[4].Value -or $withQuality -ne [long]$sm.Groups[5].Value -or
   $withRisk -ne [long]$sm.Groups[6].Value){throw 'Scanner summary/day reconciliation mismatch'}
$sum=[ordered]@{schema=1;days_observed=$expected;days_with_raw=$withRaw;days_with_quality=$withQuality;days_with_minlot_risk=$withRisk;days_with_m1_signal=$withM1;days_with_m5_signal=$withM5;orders_sent=0;news_historically_verified=$false;can_claim_profit=$false}
foreach($key in @('bars_m1','bars_m5','raw_m1','raw_m5','quality_m1','quality_m5','risk_m1','risk_m5')){
 [long]$total=0
 foreach($entry in $sorted){$total+=[long]$entry[$key]}
 $sum[$key]=$total
}
$weekdays=0;$weekend=0
foreach($entry in $sorted){
 $d=[datetime]::ParseExact(([string]$entry['day']),'yyyyMMdd',[Globalization.CultureInfo]::InvariantCulture)
 if($d.DayOfWeek -in @([DayOfWeek]::Saturday,[DayOfWeek]::Sunday)){$weekend++}else{$weekdays++}
}
$sum['weekdays_with_ticks']=$weekdays
$sum['weekend_dates_with_ticks']=$weekend
if($sum.raw_m1 -lt $withM1 -or $sum.raw_m5 -lt $withM5 -or
   $sum.quality_m1 -gt $sum.raw_m1 -or $sum.quality_m5 -gt $sum.raw_m5 -or
   $sum.risk_m1 -gt $sum.quality_m1 -or $sum.risk_m5 -gt $sum.quality_m5){
 throw 'Signal totals do not reconcile with scanner day-level reports'
}
$payload=[ordered]@{summary=$sum;daily=$sorted}
New-Item -ItemType Directory -Path (Split-Path -Parent $OutPath) -Force|Out-Null
$payload|ConvertTo-Json -Depth 7|Set-Content -LiteralPath $OutPath -Encoding UTF8
Write-Host "XS1_SCANNER_PARSED days=$expected raw_days=$withRaw quality_days=$withQuality risk_days=$withRisk m1_days=$withM1 m5_days=$withM5 orders=0"
