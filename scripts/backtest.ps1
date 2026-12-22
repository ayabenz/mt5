$ErrorActionPreference = 'Stop'
$homePath = $env:MT5_HOME
if (!$homePath) { throw 'MT5_HOME required' }
$terminal = Join-Path $homePath 'terminal64.exe'
if (!(Test-Path $terminal)) { throw 'Terminal missing' }
if (Get-Process terminal64 -ErrorAction SilentlyContinue) { throw 'Use a dedicated tester terminal with no existing terminal process' }
$out = Join-Path $env:GITHUB_WORKSPACE 'output'
$profiles = Join-Path $homePath 'MQL5\Profiles\Tester'
New-Item -ItemType Directory -Force $profiles | Out-Null
Copy-Item "$env:GITHUB_WORKSPACE\configs\technical.set" (Join-Path $profiles 'technical.set') -Force
$symbol = $env:MT5_SYMBOL
if (!$symbol) { $symbol = 'XAUUSD' }
if ($symbol -notmatch '^[A-Za-z0-9._-]+$') { throw 'Invalid symbol' }
$periods = @(
    @{ Name='backtest'; From='2023.01.01'; To='2025.05.01' },
    @{ Name='validation'; From='2025.05.01'; To='2026.02.01' },
    @{ Name='holdout'; From='2026.02.01'; To='2026.12.01' }
)
foreach ($period in $periods) {
    $name = $period.Name
    $ini = Join-Path $out "$name.ini"
    $report = Join-Path $homePath "$name.htm"
    Remove-Item $report -ErrorAction SilentlyContinue
    @"
[Tester]
Expert=XAUUSD_Scalper_V1.ex5
ExpertParameters=technical.set
Symbol=$symbol
Period=M5
Model=4
ExecutionMode=-1
Optimization=0
FromDate=$($period.From)
ToDate=$($period.To)
Deposit=1000
Currency=USD
Leverage=100
Report=$name.htm
ReplaceReport=1
ShutdownTerminal=1
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
"@ | Set-Content -Path $ini -Encoding Unicode
    $p = Start-Process $terminal -ArgumentList ('/portable /config:"' + $ini + '"') -PassThru
    if (!$p.WaitForExit(3000000)) { $p.Kill(); throw "Tester timed out: $name" }
    if (!(Test-Path $report)) { throw "Missing report: $name" }
    Copy-Item $report $out -Force
    Get-ChildItem $homePath -Filter "$name*.png" | Copy-Item -Destination $out -Force
}
