$ErrorActionPreference='Stop'
$homePath=$env:MT5_HOME
$login=$env:HFM_DEMO_LOGIN
$password=$env:HFM_DEMO_PASSWORD
$server='HFMarketsGlobal-Demo4'
# Use broker-published direct Demo4 service endpoint; retain account server verification.
$connectionTarget='sgp-gep-mt5.dcglobalfarm.com:40405'
if (!$homePath -or !(Test-Path (Join-Path $homePath 'terminal64.exe'))) { throw 'MT5 installation missing' }
if ($login -notmatch '^\d{4,20}$' -or [string]::IsNullOrWhiteSpace($password)) { throw 'HFM demo secrets missing' }
if ($server -notmatch '(?i)Demo') { throw 'Refusing non-demo server' }
$editor=Join-Path $homePath 'metaeditor64.exe'
$terminal=Join-Path $homePath 'terminal64.exe'
$src=Join-Path $homePath 'MQL5\Scripts\HFM_Login_Probe.mq5'
$binary=[IO.Path]::ChangeExtension($src,'.ex5')
$log=Join-Path $env:RUNNER_TEMP 'hfm-login-compile.log'
$status=Join-Path $env:APPDATA 'MetaQuotes\Terminal\Common\Files\hfm-login-probe.status'
$cfg=Join-Path $env:RUNNER_TEMP 'hfm-login-connection.ini'
New-Item -ItemType Directory -Force (Split-Path -Parent $src) | Out-Null
Copy-Item -LiteralPath (Join-Path $env:GITHUB_WORKSPACE 'scripts\HFM_Login_Probe.mq5') -Destination $src -Force
Remove-Item -LiteralPath $binary,$log,$status,$cfg -Force -ErrorAction SilentlyContinue
try {
    $compile=Start-Process -FilePath $editor -ArgumentList ('/portable /compile:"'+$src+'" /log:"'+$log+'"') -PassThru
    if (!$compile.WaitForExit(120000)) { Stop-Process -Id $compile.Id -Force -ErrorAction SilentlyContinue; throw 'Login probe compilation timed out' }
    if (!(Test-Path -LiteralPath $log)) { throw 'Probe compiler log missing' }
    $result=Get-Content -LiteralPath $log -Raw
    # Only report aggregate success; no executable code embeds account information.
    if (!(Test-Path -LiteralPath $binary) -or $result -notmatch '(?i)\b0 errors?\b') {
        throw 'Login probe compile failed; review compiler artifact privately'
    }
    Write-Host 'Login probe compiled: 0 errors'
    Write-Host 'Attempting broker-published Demo4 endpoint on port 40405; account identity remains private.'
    $body=@"
[Common]
Login=$login
Password=$password
Server=$connectionTarget
KeepPrivate=0
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
[StartUp]
Script=HFM_Login_Probe
Symbol=XAUUSD
Period=M5
ShutdownTerminal=1
"@
    # Credentials are confined to this temporary INI and removed in finally.
    Set-Content -LiteralPath $cfg -Value $body -Encoding Unicode
    $p=Start-Process -FilePath $terminal -ArgumentList ('/portable /config:"'+$cfg+'"') -PassThru
    $deadline=(Get-Date).AddMinutes(3)
    while (!(Test-Path -LiteralPath $status) -and (Get-Date) -lt $deadline -and !$p.HasExited) {
        Start-Sleep -Seconds 5
        $p.Refresh()
    }
    if (!(Test-Path -LiteralPath $status)) {
        Write-Host 'Login probe did not produce a result. Terminal launch or startup-script execution unverified.'
        & (Join-Path $env:GITHUB_WORKSPACE 'scripts/mt5-diagnostics.ps1') -TerminalHome $homePath
        throw 'No live login/quote probe result'
    }
    $fields=@{}
    foreach ($line in (Get-Content -LiteralPath $status)) {
        if ($line -match '^([a-z_]+)=(.*)$') { $fields[$matches[1]]=$matches[2] }
    }
    $connection=($fields['connected'] -eq 'true')
    $loginMatches=($fields['login'] -eq $login)
    $serverMatches=($fields['server'] -ceq $server)
    $symbol=($fields['symbol_selected'] -eq 'true')
    $quote=($fields['quote_available'] -eq 'true')
    $tickUnix=0L
    [void][long]::TryParse([string]$fields['quote_time'], [ref]$tickUnix)
    $tickAge='unknown'
    if ($tickUnix -gt 0) { $tickAge=[math]::Round(([DateTimeOffset]::UtcNow.ToUnixTimeSeconds()-$tickUnix)/60,1) }
    Write-Host "HFM demo connection probe: connected=$connection; login_matches_secret=$loginMatches; server_matches=$serverMatches; XAUUSD_selected=$symbol; quote_available=$quote; quote_age_minutes=$tickAge"
    if (!$connection -or !$loginMatches -or !$serverMatches -or !$symbol -or !$quote) {
        throw 'HFM demo connection or XAUUSD quote not verified'
    }
    Write-Host 'HFM demo login, server and XAUUSD quote verified. No order was sent.'
} finally {
    Remove-Item -LiteralPath $cfg,$status -Force -ErrorAction SilentlyContinue
    Remove-Item Env:\HFM_DEMO_LOGIN,Env:\HFM_DEMO_PASSWORD -ErrorAction SilentlyContinue
    Get-Process -Name 'terminal64' -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $terminal } | Stop-Process -Force -ErrorAction SilentlyContinue
}
