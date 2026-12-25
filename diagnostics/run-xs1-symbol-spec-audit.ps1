$ErrorActionPreference='Stop'
if(-not $env:MT5_HOME){throw 'MT5_HOME missing'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){throw 'HFM demo credentials missing'}
$homePath=$env:MT5_HOME
$editor=Join-Path $homePath 'metaeditor64.exe'
$terminal=Join-Path $homePath 'terminal64.exe'
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics\XS1_Symbol_Spec_Audit.mq5'
$dest=Join-Path $homePath 'MQL5\Scripts\XS1_Symbol_Spec_Audit.mq5'
$exe=[IO.Path]::ChangeExtension($dest,'.ex5')
$compilerLog=Join-Path $env:RUNNER_TEMP 'xs1-spec-compile.log'
$config=Join-Path $env:RUNNER_TEMP 'xs1-spec-demo.ini'
$csv=Join-Path $homePath 'MQL5\Files\xs1-symbol-spec-audit.csv'
$output=Join-Path $env:GITHUB_WORKSPACE 'output\xs1-symbol-spec-audit.json'
$proc=$null
New-Item -ItemType Directory -Force (Split-Path $dest -Parent),(Split-Path $output -Parent) | Out-Null
Remove-Item -LiteralPath $exe,$compilerLog,$csv,$config -Force -ErrorAction SilentlyContinue
try {
  if(-not (Test-Path (Join-Path $homePath 'bases\Custom'))){throw 'Native HistData snapshot not restored'}
  Copy-Item -LiteralPath $src -Destination $dest -Force
  $p=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$compilerLog+'"') -PassThru
  if(-not $p.WaitForExit(150000)){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue;throw 'Compile timed out'}
  if(-not (Test-Path $exe) -or -not (Test-Path $compilerLog) -or (Get-Content $compilerLog -Raw) -notmatch '(?i)\b0 errors?\b'){
    throw 'Symbol specification audit MQL5 compile not verified'
  }
  Write-Host 'XS1_SPEC_COMPILE_SUCCESS errors=0'
  $ini=@"
[Common]
Login=$env:HFM_DEMO_LOGIN
Password=$env:HFM_DEMO_PASSWORD
Server=HFMarketsGlobal-Demo4
KeepPrivate=0
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
[StartUp]
Script=XS1_Symbol_Spec_Audit
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
  Set-Content -LiteralPath $config -Value $ini -Encoding Unicode
  $proc=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$config+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(5)
  while((Get-Date) -lt $deadline){
    if(Test-Path $csv){
      try {
        $rows=@(Import-Csv -LiteralPath $csv -ErrorAction Stop)
        if($rows.Count -eq 2){break}
      }catch{}
    }
    $proc.Refresh()
    if($proc.HasExited){break}
    Start-Sleep -Seconds 4
  }
  if(-not (Test-Path $csv)){throw 'MT5 did not create audit evidence'}
  $rows=@(Import-Csv -LiteralPath $csv)
  if($rows.Count -ne 2){throw "Expected two symbol rows, got $($rows.Count)"}
  if(-not $proc.WaitForExit(45000)){throw 'MT5 did not exit cleanly after audit'}
  $broker=@($rows|Where-Object {$_.source -eq 'broker'})
  $research=@($rows|Where-Object {$_.source -eq 'research'})
  if($broker.Count -ne 1 -or $research.Count -ne 1){throw 'Missing HFM or HistData row'}
  if($broker[0].exists -ne '1' -or $research[0].exists -ne '1' -or $research[0].custom -ne '1'){
    throw 'HFM or HistData registration failed'
  }
  $keys=@('point','digits','tick_size','tick_value','tick_value_profit','tick_value_loss',
    'contract_size','volume_min','volume_max','volume_step','calc_mode','trade_mode',
    'stops_level_points','freeze_level_points','base_ccy','profit_ccy','margin_ccy')
  $diff=@()
  foreach($key in $keys){
    if($broker[0].$key -cne $research[0].$key){
      $diff+= [ordered]@{field=$key;broker=$broker[0].$key;research=$research[0].$key}
    }
  }
  $summary=[ordered]@{
    stage='XAUUSD Strategy 1 broker-execution symbol audit'
    execution_broker='HFM Demo4'
    symbol_broker='XAUUSD'
    symbol_research='XAUUSD_HISTDATA'
    source_snapshot='Existing restored 47-month HistData native state'
    no_trades_sent=$true
    broker_spec=@{}
    research_spec=@{}
    mismatches=$diff
    specification_matches=($diff.Count -eq 0)
    account_currency_not_assumed='OrderCalcProfit amounts use demo account currency; do not interpret them as IDR unless independently verified'
    commission_not_measured=$true
    swap_not_measured=$true
    realistic_historical_slippage_not_measured=$true
  }
  foreach($item in @(@{row=$broker[0];name='broker_spec'},@{row=$research[0];name='research_spec'})){
    $obj=$item.row
    $data=[ordered]@{}
    foreach($key in $keys){$data[$key]=$obj.$key}
    foreach($key in @('has_quote','current_spread_price','test_volume','test_adverse_price_move',
      'ordercalc_buy_ok','ordercalc_buy_pnl','ordercalc_buy_error','ordercalc_sell_ok','ordercalc_sell_pnl',
      'ordercalc_sell_error','ordercalc_margin_ok','ordercalc_margin','ordercalc_margin_error')){$data[$key]=$obj.$key}
    $summary[$item.name]=$data
  }
  $summary|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $output -Encoding UTF8
  Write-Host "XS1_SPEC_SUMMARY mismatched_fields=$($diff.Count) hfm_quote=$($broker[0].has_quote) histdata_quote=$($research[0].has_quote) broker_profit_calc=$($broker[0].ordercalc_buy_ok) histdata_profit_calc=$($research[0].ordercalc_buy_ok)"
  foreach($d in $diff){Write-Host "XS1_SPEC_DIFFERENCE field=$($d.field) values_omitted_from_logs=true"}
  if($broker[0].ordercalc_buy_ok -ne '1' -or $research[0].ordercalc_buy_ok -ne '1'){
    Write-Host 'XS1_SPEC_WARNING at least one OrderCalcProfit query unavailable. Do not certify risk equivalence.'
  }
}finally{
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item -LiteralPath $config -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
