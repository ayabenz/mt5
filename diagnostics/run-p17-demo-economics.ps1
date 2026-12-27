$ErrorActionPreference='Stop'
# Read-only HFM demo economics verification, no trading.
if(-not $env:MT5_HOME){throw 'MT5_HOME missing'}
if($env:HFM_DEMO_LOGIN -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($env:HFM_DEMO_PASSWORD)){
  throw 'Demo credentials unavailable'
}
$terminalHome=$env:MT5_HOME
$editor=Join-Path $terminalHome 'metaeditor64.exe'
$terminal=Join-Path $terminalHome 'terminal64.exe'
$src=Join-Path $env:GITHUB_WORKSPACE 'diagnostics/P17_Demo_Broker_Economics.mq5'
$dest=Join-Path $terminalHome 'MQL5/Scripts/P17_Demo_Broker_Economics.mq5'
$ex5=[IO.Path]::ChangeExtension($dest,'.ex5')
$compileLog=Join-Path $env:RUNNER_TEMP 'p17-demo-compile.log'
$cfg=Join-Path $env:RUNNER_TEMP 'p17-demo-config.ini'
$csv=Join-Path $terminalHome 'MQL5/Files/p17-demo-broker-economics.csv'
$statusFile=Join-Path $terminalHome 'MQL5/Files/p17-demo-status.txt'
$output=Join-Path $env:GITHUB_WORKSPACE 'output/p17-demo-broker-economics.json'
$proc=$null
New-Item -ItemType Directory -Force -Path (Split-Path $dest -Parent),(Split-Path $output -Parent) | Out-Null
Remove-Item -LiteralPath $ex5,$compileLog,$cfg,$csv,$statusFile -Force -ErrorAction SilentlyContinue
try {
  $code=Get-Content $src -Raw
  if($code -notmatch 'OrderCalcProfit' -or $code -notmatch 'OrderCalcMargin' -or
     $code -notmatch 'P17_REFUSED_NON_DEMO_ACCOUNT'){throw 'Read-only risk gates missing'}
  foreach($pattern in @('OrderSend\s*\(','PositionOpen\s*\(','CustomTicksReplace\s*\(')){
    if($code -match $pattern){throw 'Trade or data mutation forbidden'}
  }
  Copy-Item $src $dest -Force
  $p=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$dest+'" /log:"'+$compileLog+'"') -PassThru
  if(-not $p.WaitForExit(180000)){Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue;throw 'Compile timed out'}
  if(-not (Test-Path $compileLog) -or -not (Test-Path $ex5) -or
     (Get-Content $compileLog -Raw) -notmatch '(?i)\b0 errors?\b'){
    throw 'MetaEditor failed read-only broker probe compile'
  }
  Write-Host 'P17_DEMO_PROBE_COMPILED errors=0'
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
Script=P17_Demo_Broker_Economics
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
  # Never print the temporary ini: demo login and password contained inside.
  Set-Content -LiteralPath $cfg -Value $ini -Encoding Unicode
  $proc=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$cfg+'"') -PassThru
  $deadline=(Get-Date).AddMinutes(6)
  while((Get-Date) -lt $deadline){
    if(Test-Path $csv){
      try {
        $rows=@(Import-Csv -LiteralPath $csv -ErrorAction Stop)
        if($rows.Count -eq 1){break}
      }catch{}
    }
    $proc.Refresh()
    if($proc.HasExited){break}
    Start-Sleep -Seconds 4
  }
  if(-not (Test-Path $csv)){
    if(Test-Path $statusFile){Write-Host ('P17_SCRIPT_STATUS '+(Get-Content $statusFile -Raw))}
    throw 'HFM demo did not create economics file'
  }
  $rows=@(Import-Csv -LiteralPath $csv)
  if($rows.Count -ne 1){
    if(Test-Path $statusFile){Write-Host ('P17_SCRIPT_STATUS '+(Get-Content $statusFile -Raw))}
    throw 'Expected one broker quote row'
  }
  $row=$rows[0]
  if($row.symbol -ne 'XAUUSD' -or $row.orders_sent -ne '0'){throw 'Unexpected symbol or trade operation'}
  if(-not $proc.WaitForExit(45000)){throw 'MT5 did not exit after read-only probe'}
  $keys=@('minlot','vol_step','vol_max','tick_size','tick_value_loss',
    'contract_oz','bid','ask','spread','stop_price_distance','loss_buy_minlot',
    'loss_sell_minlot','margin_buy_minlot','margin_sell_minlot','required_equity_buy_1pct',
    'required_equity_sell_1pct')
  $numeric=[ordered]@{}
  foreach($key in $keys){
    $value=0.0
    if(-not [double]::TryParse($row.$key,[Globalization.NumberStyles]::Float,
      [Globalization.CultureInfo]::InvariantCulture,[ref]$value)){
      throw "Invalid broker numeric field $key"
    }
    $numeric[$key]=$value
  }
  if($numeric.minlot -le 0 -or $numeric.contract_oz -le 0){
    throw 'Invalid demo broker volume or contract specification'
  }
  $result=[ordered]@{
    schema=1
    source='HFM Demo4 terminal symbol specification read-only'
    tested_at_utc=[datetime]::UtcNow.ToString('o')
    symbol='XAUUSD'
    broker_session_connected=($row.demo_account_connected -eq '1')
    account_currency=$row.account_currency
    quote_reference_kind=$row.quote_reference_kind
    loss_per_minlot_verified=($row.demo_account_connected -eq '1' -and $row.losses_verified_positive -eq '1')
    profit_buy_calc_ok=($row.profit_buy_calc_ok -eq '1')
    profit_sell_calc_ok=($row.profit_sell_calc_ok -eq '1')
    profit_buy_error_code=[int]$row.profit_buy_error
    profit_sell_error_code=[int]$row.profit_sell_error
    margin_calculation_verified=($row.margin_buy_calc_ok -eq "1" -and $row.margin_sell_calc_ok -eq "1")
    margin_buy_error_code=[int]$row.margin_buy_error
    margin_sell_error_code=[int]$row.margin_sell_error
    historical_or_live_execution_parity=$false
    profit_ccy=$row.profit_ccy
    margin_ccy=$row.margin_ccy
    volume_and_risk=$numeric
    stop_level_points=[int]$row.stop_level_points
    project_equity_scenario_idr=6000000
    eligible_at_project_6m_without_commission=($row.demo_account_connected -eq '1' -and $row.losses_verified_positive -eq '1' -and $row.account_currency -eq 'IDR' -and
      $numeric.loss_buy_minlot -le 60000 -and $numeric.loss_sell_minlot -le 60000)
    demo_balance_and_free_margin_redacted=$true
    commission_measured=$false
    source_tick_vs_broker_quote_parity=$false
    actual_order_fills_verified=$false
    orders_sent=0
    training_only=$true
    validation_evaluated=$false
    holdout_evaluated=$false
    trading_approved=$false
  }
  $result|ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $output -Encoding UTF8
  Write-Host "P17_ACTUAL_DEMO_BROKER_SPEC_DONE minlot=$($numeric.minlot) contract=$($numeric.contract_oz) loss_buy=$($numeric.loss_buy_minlot) loss_sell=$($numeric.loss_sell_minlot) account_currency=$($row.account_currency) session_connected=$($row.demo_account_connected) approved=false"
} finally {
  if($proc -and -not $proc.HasExited){Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue}
  Remove-Item -LiteralPath $cfg -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
}
