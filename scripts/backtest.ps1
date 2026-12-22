$ErrorActionPreference = 'Stop'
# Dedicated self-hosted Windows runner with an already-authorized HFM MT5 DEMO terminal.
$homePath = $env:MT5_HOME
if ([string]::IsNullOrWhiteSpace($homePath)) { throw 'MT5_HOME must point to a dedicated, writable MT5 portable installation' }
$terminal = Join-Path $homePath 'terminal64.exe'
$editor = Join-Path $homePath 'metaeditor64.exe'
if (!(Test-Path $terminal) -or !(Test-Path $editor)) { throw 'MT5 terminal or MetaEditor not found in MT5_HOME' }
if (Get-Process terminal64 -ErrorAction SilentlyContinue) { throw 'A terminal64 process is already running. Use a separate dedicated tester instance.' }
$symbol = $env:MT5_SYMBOL
if ([string]::IsNullOrWhiteSpace($symbol)) { throw 'MT5_SYMBOL is required: use the exact HFM Market Watch symbol, including suffix' }
if ($symbol -notmatch '^XAUUSD[A-Za-z0-9._#-]*$') { throw 'Invalid gold symbol: expected XAUUSD with optional HFM suffix' }
$periodName = $env:MT5_TEST_PERIOD
if ($periodName -notin @('training','validation','holdout')) { throw 'MT5_TEST_PERIOD must be training, validation or holdout' }
$periods = @{
    training   = @{ From='2023.01.01'; To='2025.04.30' }
    validation = @{ From='2025.05.01'; To='2026.01.31' }
    holdout    = @{ From='2026.02.01'; To='2026.11.30' }
}
$period = $periods[$periodName]
$out = Join-Path $env:GITHUB_WORKSPACE 'output'
New-Item -ItemType Directory -Force $out | Out-Null
# Explicit technical-only test. This does NOT validate historical news filtering.
$profiles = Join-Path $homePath 'MQL5\Profiles\Tester'
New-Item -ItemType Directory -Force $profiles | Out-Null
Copy-Item (Join-Path $env:GITHUB_WORKSPACE 'configs\technical.set') (Join-Path $profiles 'technical.set') -Force
$expert = Join-Path $homePath 'MQL5\Experts\XAUUSD_Scalper_V1.ex5'
if (!(Test-Path $expert)) { throw 'Compiled Expert .ex5 missing from portable terminal' }
# Account must be connected to the HFM DEMO server manually before runner starts.
# Do not write credentials, login numbers, or account reports into workflow logs.
$ini = Join-Path $env:RUNNER_TEMP "mt5-$periodName.ini"
$reportName = "$periodName.htm"
$report = Join-Path $homePath $reportName
Remove-Item $report -ErrorAction SilentlyContinue
try {
@"
[Tester]
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=technical.set
Symbol=$symbol
Period=M5
Model=4
Optimization=0
FromDate=$($period.From)
ToDate=$($period.To)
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
"@ | Set-Content -LiteralPath $ini -Encoding Unicode
    $p = Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"' + $ini + '"') -PassThru
    if (!$p.WaitForExit(3600000)) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue; throw "Tester timed out: $periodName" }
    if (!(Test-Path $report)) { throw "Tester did not generate report: $periodName. Verify HFM demo login, symbol, tick history, and MT5 journal locally." }
    if ((Get-Item $report).Length -lt 1000) { throw "Tester report appears incomplete: $periodName" }
    Copy-Item $report (Join-Path $out $reportName) -Force
    $manifest = @{
      broker = 'HFM demo (verify in report)'
      symbol = $symbol
      period = $periodName
      from = $period.From
      to = $period.To
      model = 'Every tick based on real ticks'
      news_filter = 'NOT TESTED: AllowTesterWithoutNews=true'
      warning = 'Check report and logs for missing history, no trades, and rejected orders before using metrics.'
    } | ConvertTo-Json
    Set-Content (Join-Path $out "$periodName-manifest.json") $manifest -Encoding UTF8
} finally {
    Remove-Item $ini -ErrorAction SilentlyContinue
}
