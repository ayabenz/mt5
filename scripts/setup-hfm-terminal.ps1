$ErrorActionPreference='Stop'
# HFM-branded MT5 installer linked by the official HFM platform page.
# Use only in an isolated demo login-check job; no account session is cached.
$installerUrl='https://download.terminal.free/cdn/web/12018/mt5/hfmarketsglobal5setup.exe'
# Cache only the signed installer; a GitHub-hosted runner still starts fresh.
$cachedInstaller=if($env:HFM_INSTALLER_CACHE_DIR){Join-Path $env:HFM_INSTALLER_CACHE_DIR 'hfmarketsglobal5setup.exe'}else{''}
$installer=if($cachedInstaller){$cachedInstaller}else{Join-Path $env:RUNNER_TEMP 'hfmarketsglobal5setup.exe'}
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
  if($cachedInstaller){New-Item -ItemType Directory -Force -Path (Split-Path $installer -Parent)|Out-Null}
  $reuse=(Test-Path -LiteralPath $installer -PathType Leaf)
  if($reuse -and (Get-AuthenticodeSignature -LiteralPath $installer).Status -ne 'Valid'){
    Remove-Item -LiteralPath $installer -Force
    $reuse=$false
  }
  if(-not $reuse){
    Write-Host 'Fetching signed HFM installer (no verified cache entry).'
    Invoke-WebRequest -Uri $installerUrl -OutFile $installer
  }else{
    Write-Host 'Reusing HFM installer binary from workflow cache.'
  }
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
$header=Join-Path $homePath 'MQL5\Include\Trade\Trade.mqh'
if(!(Test-Path -LiteralPath $header -PathType Leaf)){
  Write-Host 'HFM standard MQL5 library not initialized; starting first-run terminal bootstrap.'
  $terminal=Join-Path $homePath 'terminal64.exe'
  $boot=Start-Process -FilePath $terminal -ArgumentList '/portable' -PassThru
  try {
    $deadline=(Get-Date).AddMinutes(4)
    while(!(Test-Path -LiteralPath $header -PathType Leaf) -and (Get-Date) -lt $deadline){
      Start-Sleep -Seconds 5
    }
  } finally {
    if(!$boot.HasExited){Stop-Process -Id $boot.Id -Force -ErrorAction SilentlyContinue}
  }
}
if(!(Test-Path -LiteralPath $header -PathType Leaf)){
  throw 'HFM standard library Trade.mqh missing after terminal bootstrap; refuse compile'
}
Write-Host 'HFM-branded MT5 terminal and standard MQL5 Trade library verified.'
"MT5_HOME=$homePath" >> $env:GITHUB_ENV
