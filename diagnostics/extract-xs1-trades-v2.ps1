param(
 [Parameter(Mandatory=$true)][string]$TerminalHome,
 [Parameter(Mandatory=$true)][string]$OutPath
)
$ErrorActionPreference='Stop'
$fields=@('id','dir','hour','rsi','atr','spread','h1gap','m15gap','pullback','candle',
         'sl_distance','lot','hold_sec','be_mod','trail_mod','reason','profit','commission','swap','exit_price',
         'mae_r','mfe_r','ledger_ok','deal_count','ledger_profit','ledger_commission','ledger_swap','ledger_fee','ledger_net')
$intFields=@('id','dir','hour','hold_sec','be_mod','trail_mod','reason','ledger_ok','deal_count')
$float='-?(?:\d{1,12})(?:\.\d{1,8})?'
$pattern='^XS1_TRADE_TRACE_V2'
foreach($f in $fields){
 $grammar=if($f -in $intFields){'-?\d{1,12}'}else{$float}
 $pattern+=';'+$f+'=('+ $grammar +')'
}
$pattern+='$'
$dirs=@((Join-Path $TerminalHome 'Tester\logs'),(Join-Path $TerminalHome 'MQL5\Logs'),(Join-Path $TerminalHome 'logs'))
$agents=Join-Path $TerminalHome 'Tester'
if(Test-Path -LiteralPath $agents){
 foreach($agent in @(Get-ChildItem $agents -Directory -ErrorAction SilentlyContinue|Where-Object {$_.Name -like 'Agent*'}|Select-Object -First 16)){
  $dirs+=Join-Path $agent.FullName 'logs'
 }
}
$found=@{}
foreach($dir in $dirs){
 if(-not (Test-Path -LiteralPath $dir)){continue}
 $logs=@(Get-ChildItem $dir -File -ErrorAction SilentlyContinue|Where-Object {$_.Extension -in @('.log','.txt')}|
       Sort-Object LastWriteTimeUtc -Descending|Select-Object -First 3)
 foreach($file in $logs){
  foreach($line in @(Get-Content -LiteralPath $file.FullName -Tail 18000 -ErrorAction SilentlyContinue)){
   $ix=$line.IndexOf('XS1_TRADE_TRACE_V2;',[StringComparison]::Ordinal)
   if($ix -lt 0){continue}
   $p=$line.Substring($ix).Trim()
   $m=[regex]::Match($p,$pattern)
   if(-not $m.Success){continue}
   $one=[ordered]@{}
   for($k=0;$k -lt $fields.Count;$k++){
    $v=$m.Groups[$k+1].Value
    $one[$fields[$k]]=if($fields[$k] -in $intFields){[long]::Parse($v,[Globalization.CultureInfo]::InvariantCulture)}else{[double]::Parse($v,[Globalization.CultureInfo]::InvariantCulture)}
   }
   $signature=$m.Value
   if(-not $found.ContainsKey($signature)){$found[$signature]=[pscustomobject]$one}
  }
 }
}
$rows=@($found.Values|Sort-Object id)
if($rows.Count -eq 0){throw 'No sanitized EA transaction diagnostics in tester journals'}
# Only derived numerical data; never export raw broker journal/account/order IDs.
$stats=@()
foreach($direction in @(1,-1)){
 $subset=@($rows|Where-Object {$_.dir -eq $direction})
 $pnl=[double](($subset|Measure-Object profit -Sum).Sum)
 $w=@($subset|Where-Object {$_.profit -gt 0})
 $los=@($subset|Where-Object {$_.profit -lt 0})
 $stats+=[ordered]@{
  direction=if($direction -eq 1){'BUY'}else{'SELL'}
  trades=$subset.Count;wins=$w.Count;losses=$los.Count
  net_profit=$pnl
  median_hold_sec=$(if($subset.Count){$sorted=@($subset|Sort-Object hold_sec);[long]$sorted[[int][Math]::Floor(($sorted.Count-1)/2)].hold_sec}else{0})
  avg_spread=$(if($subset.Count){[math]::Round([double](($subset|Measure-Object spread -Average).Average),4)}else{0})
  avg_rsi=$(if($subset.Count){[math]::Round([double](($subset|Measure-Object rsi -Average).Average),2)}else{0})
  be_modified_trades=@($subset|Where-Object {$_.be_mod -gt 0}).Count
  trail_modified_trades=@($subset|Where-Object {$_.trail_mod -gt 0}).Count
 }
}
$sum=[double](($rows|Measure-Object profit -Sum).Sum)
$grossProf=[double](($rows|Where-Object {$_.profit -gt 0}|Measure-Object profit -Sum).Sum)
$grossLoss=[double](($rows|Where-Object {$_.profit -lt 0}|Measure-Object profit -Sum).Sum)
$out=[ordered]@{
 schema=2;source='EA OnTradeTransaction complete-position deal ledger with OnTick MAE/MFE'
 experimental_instrumentation_only=$true;raw_journal_exported=$false
 note='ledger_net sums all entry+exit deal profit, commission, swap and fee for position identifier; partial closes require separate reconciliation. MAE/MFE are observed tick-to-tick, not guaranteed to include missed tester tick events.'
 trades_logged=$rows.Count;sum_exit_deal_profit=$sum;gross_profit=$grossProf;gross_loss=$grossLoss
 total_position_ledger_net=[double](($rows|Where-Object {$_.ledger_ok -eq 1}|Measure-Object ledger_net -Sum).Sum)
 ledger_failures=@($rows|Where-Object {$_.ledger_ok -ne 1}).Count
 mae_r_median=$(if($rows.Count){$ordered=@($rows|Sort-Object mae_r);$ordered[[int][math]::Floor(($rows.Count-1)/2)].mae_r}else{$null})
 mfe_r_median=$(if($rows.Count){$ordered=@($rows|Sort-Object mfe_r);$ordered[[int][math]::Floor(($rows.Count-1)/2)].mfe_r}else{$null})
 buy_sell=$stats
 exit_reasons=@($rows|Group-Object reason|Sort-Object Name|ForEach-Object{
  [ordered]@{reason=[int]$_.Name;count=$_.Count;net_profit=[double](($_.Group|Measure-Object profit -Sum).Sum)}
 })
 trades=@($rows)
}
New-Item -ItemType Directory -Force -Path (Split-Path $OutPath -Parent)|Out-Null
$out|ConvertTo-Json -Depth 9|Set-Content -LiteralPath $OutPath -Encoding UTF8
Write-Host "XS1_TRACE_V2_CAPTURE entries=$($rows.Count) BUY=$($stats[0].trades) SELL=$($stats[1].trades) exit_profit=$sum anonymized=true"
