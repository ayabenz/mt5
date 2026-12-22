$ErrorActionPreference='Stop'
# HFM-branded MT5 installer linked by the official HFM platform page.
# Use only in an isolated demo login-check job; no account session is cached.
$installerUrl='https://download.terminal.free/cdn/web/12018/mt5/hfmarketsglobal5setup.exe'
$installer=Join-Path $env:RUNNER_TEMP 'hfmarketsglobal5setup.exe'
function Find-HfmTerminal {
  if(!(Test-Path -LiteralPath $env:ProgramFiles)){ return $null }
  foreach($dir in (Get-ChildItem -LiteralPath $env:ProgramFiles -Directory -ErrorAction SilentlyContinue |
       Where-Object {$_.Name -match '(?i)HFMarkets|HFM|HotForex'})) {
    $target=Join-Path $dir.FullName 'terminal64.exe'
    if(Test-Path -LiteralPath $target -PathType Leaf){return (Split-Path -Parent $target)}
  }
  return $null
}
$homePath=Find-HfmTerminal
if(!$homePath){
  Write-Host 'Installing official HFM-branded MT5 into isolated login runner.'
  Invoke-WebRequest -Uri $installerUrl -OutFile $installer
  if((Get-AuthenticodeSignature -LiteralPath $installer).Status -ne 'Valid'){
    throw 'HFM MT5 installer signature is invalid; refusing execution'
  }
  Start-Process -FilePath $installer -ArgumentList '/auto' -PassThru | Out-Null
  $deadline=(Get-Date).AddMinutes(7)
  do {
    Start-Sleep -Seconds 5
    $homePath=Find-HfmTerminal
  } while(!$homePath -and (Get-Date) -lt $deadline)
  if(!$homePath){throw 'Official HFM MT5 terminal not found after installer'}
}
$editor=Join-Path $homePath 'metaeditor64.exe'
if(!(Test-Path -LiteralPath $editor)){throw 'HFM MetaEditor missing'}
Write-Host 'HFM-branded MT5 terminal executable verified.'
"MT5_HOME=$homePath" >> $env:GITHUB_ENV
