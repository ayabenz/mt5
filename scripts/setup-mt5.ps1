$ErrorActionPreference = 'Stop'
$homePath = Join-Path $env:ProgramFiles 'MetaTrader 5'
$editor = Join-Path $homePath 'metaeditor64.exe'
$terminal = Join-Path $homePath 'terminal64.exe'
$header = Join-Path $homePath 'MQL5\Include\Trade\Trade.mqh'
if ((Test-Path $editor) -and (Test-Path $terminal) -and (Test-Path $header)) {
    Write-Host 'MT5 installation reused from GitHub Actions cache.'
    "MT5_HOME=$homePath" >> $env:GITHUB_ENV
    exit 0
}
Write-Host 'MT5 cache is unavailable or incomplete. Installing MT5.'
$installer = Join-Path $env:RUNNER_TEMP 'mt5setup.exe'
Invoke-WebRequest 'https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe' -OutFile $installer
if ((Get-AuthenticodeSignature $installer).Status -ne 'Valid') { throw 'MT5 installer signature invalid' }
Start-Process -FilePath $installer -ArgumentList '/auto' -PassThru | Out-Null
$deadline = (Get-Date).AddMinutes(8)
while (!(Test-Path $editor) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 5 }
if (!(Test-Path $editor) -or !(Test-Path $terminal)) { throw 'MT5 installation did not finish' }
if (!(Test-Path $header)) {
    $boot = Start-Process -FilePath $terminal -ArgumentList '/portable' -PassThru
    try {
        $deadline = (Get-Date).AddMinutes(5)
        while (!(Test-Path $header) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 5 }
    } finally {
        if (!$boot.HasExited) { Stop-Process -Id $boot.Id -Force -ErrorAction SilentlyContinue }
    }
}
if (!(Test-Path $header)) { throw 'MT5 standard library missing after first initialization' }
"MT5_HOME=$homePath" >> $env:GITHUB_ENV
