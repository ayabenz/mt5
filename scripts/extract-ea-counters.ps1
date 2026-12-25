param(
 [Parameter(Mandatory=$true)][string]$TerminalHome,
 [Parameter(Mandatory=$true)][string]$OutPath
)
$ErrorActionPreference='Stop'
# No raw journal output, account identifiers or free-text fields are released.
$labels=@('bars','invalid_quote','risk_lock','session','spread','position','news','no_signal','buy_signal','sell_signal','bad_prices','lot','order_failed','order_accepted','lot_volume_spec','lot_calc_profit','lot_min_risk','lot_margin','required_equity_min_idr','required_equity_max_idr','required_equity_sum_idr','min_lot_loss_min_idr','min_lot_loss_max_idr')
$dirs=@(
 (Join-Path $TerminalHome 'Tester\logs'),
 (Join-Path $TerminalHome 'MQL5\Logs'),
 (Join-Path $TerminalHome 'logs')
)
$tester=Join-Path $TerminalHome 'Tester'
if(Test-Path -LiteralPath $tester){
 foreach($d in (Get-ChildItem -LiteralPath $tester -Directory -ErrorAction SilentlyContinue | Where-Object {$_.Name -like 'Agent*'} | Select-Object -First 16)){
   $dirs+=Join-Path $d.FullName 'logs'
 }
}
$found=@()
$seen=@{}
$duplicates=0
$files=@()
foreach($d in $dirs){
 if(Test-Path -LiteralPath $d){
   $files+=@(Get-ChildItem -LiteralPath $d -File -ErrorAction SilentlyContinue | Where-Object {$_.Extension -in @('.log','.txt')} | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 3)
 }
}
foreach($file in ($files | Sort-Object FullName -Unique)){
 try{
   $lines=Get-Content -LiteralPath $file.FullName -Tail 10000 -ErrorAction Stop
   foreach($line in $lines){
     $pos=$line.IndexOf('XS1_DIAG_V1;',[StringComparison]::Ordinal)
     if($pos -lt 0){continue}
     $payload=$line.Substring($pos)
     # The entire payload must contain ONLY named integer counters, in a known order.
     $pattern='^XS1_DIAG_V1'
     foreach($k in $labels){$pattern+=';'+$k+'=(\d{1,12})'}
     $m=[regex]::Match($payload,$pattern)
     if(!$m.Success){continue}
     $signature=$m.Value
     if($seen.ContainsKey($signature)){$duplicates++;continue}
     $seen[$signature]=$true
     $item=[ordered]@{}
     for($i=0;$i -lt $labels.Count;$i++){$item[$labels[$i]]=[long]$m.Groups[$i+1].Value}
     # Optional candidate-only trailing counters. Baseline EA format stays valid.
     foreach($name in @('h1_slope_block_buy','h1_slope_block_sell')){
       $extra=[regex]::Match($payload,('(?:^|;)'+$name+'=(\d{1,12})(?:;|$)'))
       $item[$name]=$(if($extra.Success){[long]$extra.Groups[1].Value}else{0})
     }
     $found+=,$item
   }
 }catch{Write-Host 'Tester diagnostics: inaccessible journal ignored.'}
}
$out=[ordered]@{schema_version=1; source='EA OnDeinit tester counters'; counter_semantics='First rejection at new M5 bar; invalid_quote is per tick'; available=($found.Count -gt 0); instances=$found.Count; duplicate_records_ignored=$duplicates; counts=[ordered]@{}}
if($found.Count -gt 0){
 foreach($k in ($labels + @('h1_slope_block_buy','h1_slope_block_sell'))){
   if($k -in @('required_equity_min_idr','min_lot_loss_min_idr')){
     $values=@($found | ForEach-Object {$_[$k]} | Where-Object {$_ -gt 0})
     $out.counts[$k]= $(if($values.Count -gt 0){($values | Measure-Object -Minimum).Minimum}else{0})
   } elseif($k -in @('required_equity_max_idr','min_lot_loss_max_idr')){
     $values=@($found | ForEach-Object {$_[$k]} | Where-Object {$_ -gt 0})
     $out.counts[$k]= $(if($values.Count -gt 0){($values | Measure-Object -Maximum).Maximum}else{0})
   }else{
     [long]$sum=0
     foreach($inst in $found){$sum+=$inst[$k]}
     $out.counts[$k]=$sum
   }
 }
}
New-Item -ItemType Directory -Path (Split-Path -Parent $OutPath) -Force | Out-Null
$out | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $OutPath -Encoding utf8
Write-Host "EA filter diagnostics: available=$($out.available); instances=$($out.instances); duplicate_records_ignored=$duplicates; keys=$($out.counts.Count); raw_journals_not_exported=true"
