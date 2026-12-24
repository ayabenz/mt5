$ErrorActionPreference='Stop'
if($env:GITHUB_ACTIONS -ne 'true'){throw 'Clean MT5 binary cache is CI-only'}
if(-not $env:HFM_CLEAN_CACHE_DIR){throw 'HFM_CLEAN_CACHE_DIR missing'}
if($env:HFM_DEMO_LOGIN -or $env:HFM_DEMO_PASSWORD){throw 'Never stage pristine binary cache in a step exposing broker credentials'}
$cache=$env:HFM_CLEAN_CACHE_DIR
$work=Join-Path $env:RUNNER_TEMP 'hfm-mt5-work'
function Validate-Clean([string]$dir){
  foreach($file in @('terminal64.exe','metaeditor64.exe','MQL5\Include\Trade\Trade.mqh')){
    if(-not (Test-Path (Join-Path $dir $file) -PathType Leaf)){return $false}
  }
  foreach($name in @('terminal64.exe','metaeditor64.exe')){
    if((Get-AuthenticodeSignature -LiteralPath (Join-Path $dir $name)).Status -ne 'Valid'){return $false}
  }
  return $true
}
if(-not (Validate-Clean $cache)){
  if(Test-Path $cache){Remove-Item $cache -Recurse -Force}
  # Installer is Authenticode-verified by setup-hfm-terminal.ps1. No account
  # credentials are available in this step.
  & (Join-Path $env:GITHUB_WORKSPACE 'scripts/setup-hfm-terminal.ps1')
  $source=$null
  foreach($dir in (Get-ChildItem $env:ProgramFiles -Directory -ErrorAction SilentlyContinue |
    Where-Object {$_.Name -match '(?i)HFMarkets|HFM|HotForex'})){
    if(Test-Path (Join-Path $dir.FullName 'terminal64.exe')){
      $source=$dir.FullName
      break
    }
  }
  if(-not $source){throw 'HFM clean installation directory missing'}
  New-Item -ItemType Directory -Force $cache|Out-Null
  $excluded=@('bases','logs','profiles','config','Tester','MQL5\Files','MQL5\Logs')
  & robocopy $source $cache /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP /XD $excluded | Out-Null
  if($LASTEXITCODE -ge 8){throw "Clean binary cache copy failed $LASTEXITCODE"}
  if(-not (Validate-Clean $cache)){throw 'Pristine cached terminal binary validation failed'}
  Write-Host 'HFM_PRISTINE_CACHE_PREPARED account_data_not_included=true'
}else{
  Write-Host 'HFM_PRISTINE_CACHE_HIT binaries_signed=true'
}
if(Test-Path $work){throw 'Isolated working MT5 directory already exists'}
New-Item -ItemType Directory -Force -Path $work|Out-Null
# Never run MT5 directly from the cache. It could write secrets and history.
# Run only a working COPY outside of actions/cache paths.
& robocopy $cache $work /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
if($LASTEXITCODE -ge 8){throw "MT5 isolated working copy failed $LASTEXITCODE"}
if(-not (Validate-Clean $work)){throw 'Working terminal failed signed binary validation'}
"MT5_HOME=$work" >> $env:GITHUB_ENV
Write-Host 'HFM_ISOLATED_MT5_READY separate_working_copy=true credentials_not_cached=true'
# robocopy exit code 1-7 means successful copy; prevent pwsh from propagating it.
$global:LASTEXITCODE=0
