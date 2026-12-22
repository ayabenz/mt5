$ErrorActionPreference = 'Stop'
# GitHub-hosted ephemeral Windows MT5 tester. Requires HFM DEMO credentials via Actions secrets.
$homePath = $env:MT5_HOME
$login = $env:HFM_DEMO_LOGIN
$password = $env:HFM_DEMO_PASSWORD
$server = 'HFMarketsGlobal-Demo 4'
if ([string]::IsNullOrWhiteSpace($homePath) -or !(Test-Path (Join-Path $homePath 'terminal64.exe'))) { throw 'MT5_HOME must contain terminal64.exe' }
if ($login -notmatch '^\d{4,20}$') { throw 'HFM_DEMO_LOGIN secret is missing or not numeric' }
if ([string]::IsNullOrWhiteSpace($password)) { throw 'HFM_DEMO_PASSWORD secret is missing' }
if ($server -notmatch '(?i)demo') { throw 'Refusing to run without a demo-only server' }
$symbol = $env:MT5_SYMBOL
if ($symbol -notmatch '^XAUUSD[A-Za-z0-9._#-]*$') { throw 'Set MT5_SYMBOL to the exact HFM XAUUSD symbol' }
$currency = 'IDR'
$leverage = 1000
$depositRaw = $env:MT5_DEPOSIT_IDR
if ($depositRaw -notmatch '^\d{1,12}
if ($periodName -ne 'training') { throw 'Hosted test only supports training; validation/holdout remain locked' }
$from='2023.01.01'
$to='2025.04.30'
$terminal = Join-Path $homePath 'terminal64.exe'
$expert = Join-Path $homePath 'MQL5\Experts\XAUUSD_Scalper_V1.ex5'
if (!(Test-Path $expert)) { throw 'Compiled EA not installed in terminal directory' }
$profiles = Join-Path $homePath 'MQL5\Profiles\Tester'
New-Item -ItemType Directory -Force $profiles | Out-Null
Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\technical.set') (Join-Path $profiles 'technical.set') -Force
$cfg = Join-Path $env:RUNNER_TEMP 'mt5-hfm-demo-test.ini'
$report = Join-Path $homePath 'hfm-training.htm'
$reportName = 'hfm-training.htm'
Remove-Item $report -ErrorAction SilentlyContinue
# Secret values MUST NOT be printed. This file is transient, never an artifact.
try {
    $body = @"
[Common]
Login=$login
Password=$password
Server=$server
[Experts]
AllowLiveTrading=0
[Tester]
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=technical.set
Symbol=$symbol
Period=M5
Model=4
Optimization=0
FromDate=$from
ToDate=$to
Deposit=$depositIdr
Currency=$currency
Leverage=$leverage
Report=$reportName
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
    $body | Set-Content -LiteralPath $cfg -Encoding Unicode
    $p = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"' + $cfg + '"') -PassThru
    if (!$p.WaitForExit(2700000)) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; throw 'Strategy tester timeout' }
    if (!(Test-Path $report) -or (Get-Item $report).Length -lt 1000) {
        throw 'HFM demo report missing or incomplete. Check demo connectivity, symbol suffix, and real-tick availability. Raw logs and account metadata are not uploaded.'
    }
    # Avoid publishing reports/account identifiers into public repository artifacts.
    Write-Host 'Strategy Tester produced a report. Raw report is intentionally not uploaded because it may contain account information.'
    $out=Join-Path $env:GITHUB_WORKSPACE 'output'
    New-Item -ItemType Directory -Force $out | Out-Null
    [ordered]@{
      status='report_generated_not_validated'
      server='HFM Demo'
      symbol=$symbol
      period='training'
      account_currency=$currency
      simulated_initial_deposit_idr=$depositIdr
      leverage=$leverage
      from=$from
      to=$to
      model='every_tick_real_ticks_requested'
      news_filter='NOT VALIDATED - calendar bypass enabled for technical-only test'
      report_uploaded=$false
      note='Local report generated. Trades, tick coverage, execution, account type, and metrics not independently validated.'
    } | ConvertTo-Json | Set-Content (Join-Path $out 'training-status.json') -Encoding UTF8
} finally {
    Remove-Item $cfg -Force -ErrorAction SilentlyContinue
    Remove-Item $report -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\HFM_DEMO_PASSWORD,Env:\HFM_DEMO_LOGIN -ErrorAction SilentlyContinue
}
) { throw 'MT5_DEPOSIT_IDR must be a positive integer in IDR' }
$depositIdr = [long]::Parse($depositRaw, [Globalization.CultureInfo]::InvariantCulture)
if ($depositIdr -lt 100000 -or $depositIdr -gt 1000000000000) { throw 'MT5_DEPOSIT_IDR outside allowed simulation range' }
$periodName = $env:MT5_TEST_PERIOD
if ($periodName -ne 'training') { throw 'Hosted test only supports training; validation/holdout remain locked' }
$from='2023.01.01'
$to='2025.04.30'
$terminal = Join-Path $homePath 'terminal64.exe'
$expert = Join-Path $homePath 'MQL5\Experts\XAUUSD_Scalper_V1.ex5'
if (!(Test-Path $expert)) { throw 'Compiled EA not installed in terminal directory' }
$profiles = Join-Path $homePath 'MQL5\Profiles\Tester'
New-Item -ItemType Directory -Force $profiles | Out-Null
Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\technical.set') (Join-Path $profiles 'technical.set') -Force
$cfg = Join-Path $env:RUNNER_TEMP 'mt5-hfm-demo-test.ini'
$report = Join-Path $homePath 'hfm-training.htm'
$reportName = 'hfm-training.htm'
Remove-Item $report -ErrorAction SilentlyContinue
# Secret values MUST NOT be printed. This file is transient, never an artifact.
try {
    $body = @"
[Common]
Login=$login
Password=$password
Server=$server
[Experts]
AllowLiveTrading=0
[Tester]
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=technical.set
Symbol=$symbol
Period=M5
Model=4
Optimization=0
FromDate=$from
ToDate=$to
Deposit=1000
Currency=USD
Leverage=100
Report=$reportName
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@
    $body | Set-Content -LiteralPath $cfg -Encoding Unicode
    $p = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"' + $cfg + '"') -PassThru
    if (!$p.WaitForExit(2700000)) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; throw 'Strategy tester timeout' }
    if (!(Test-Path $report) -or (Get-Item $report).Length -lt 1000) {
        throw 'HFM demo report missing or incomplete. Check demo connectivity, symbol suffix, and real-tick availability. Raw logs and account metadata are not uploaded.'
    }
    # Avoid publishing reports/account identifiers into public repository artifacts.
    Write-Host 'Strategy Tester produced a report. Raw report is intentionally not uploaded because it may contain account information.'
    $out=Join-Path $env:GITHUB_WORKSPACE 'output'
    New-Item -ItemType Directory -Force $out | Out-Null
    [ordered]@{
      status='report_generated_not_validated'
      server='HFM Demo'
      symbol=$symbol
      period='training'
      from=$from
      to=$to
      model='every_tick_real_ticks_requested'
      news_filter='NOT VALIDATED - calendar bypass enabled for technical-only test'
      report_uploaded=$false
      note='Local report generated. Trades, tick coverage, execution, account type, and metrics not independently validated.'
    } | ConvertTo-Json | Set-Content (Join-Path $out 'training-status.json') -Encoding UTF8
} finally {
    Remove-Item $cfg -Force -ErrorAction SilentlyContinue
    Remove-Item $report -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\HFM_DEMO_PASSWORD,Env:\HFM_DEMO_LOGIN -ErrorAction SilentlyContinue
}
