param([Parameter(Mandatory=$true)][ValidateSet('restore','snapshot')][string]$Mode)
$ErrorActionPreference='Stop'
$server='HFMarketsGlobal-Demo4'
$symbol='XAUUSD'
$remote='hfm-drive:HFM-Demo4/XAUUSD/native-tick-cache'
$rootId='1dAp29SoL7yv3_2SbssqbMsiBbOe-Ws9c'
if(-not $env:MT5_HOME -or -not (Test-Path $env:MT5_HOME)){throw 'MT5_HOME required'}
if([string]::IsNullOrWhiteSpace($env:RCLONE_CONFIG_B64)){throw 'Missing Drive secret RCLONE_CONFIG_B64'}
if(@(Get-Process -Name terminal64 -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq (Join-Path $env:MT5_HOME 'terminal64.exe')}).Count -gt 0){
 throw 'Refusing tick cache filesystem modification while HFM MT5 terminal is running'
}
$conf=Join-Path $env:RUNNER_TEMP 'hfm-cache-rclone.conf'
$work=Join-Path $env:RUNNER_TEMP 'hfm-cache-sync'
New-Item -ItemType Directory -Path $work -Force | Out-Null
$original=@()
$manifestPath=Join-Path $work 'checkpoint.json'
function SourceFiles {
  $d=Join-Path $env:MT5_HOME "bases\$server\ticks\$symbol"
  if(-not (Test-Path -LiteralPath $d)){return @()}
  return @(Get-ChildItem -LiteralPath $d -File -Filter '*.tkc' | Where-Object { $_.Name -match '^\d{6}\.tkc$' } | Sort-Object Name)
}
function WriteCheckpoint($files) {
  $list=@($files | Sort-Object name)
  $payload=[ordered]@{
    schema_version=1
    broker='HFM'
    server=$server
    symbol=$symbol
    terminal_mode='portable'
    files=$list
    source_of_truth='sha256 verified original monthly tkc files'
    updated_utc=[DateTime]::UtcNow.ToString('o')
  }
  $payload | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
}
try{
  [IO.File]::WriteAllBytes($conf,[Convert]::FromBase64String($env:RCLONE_CONFIG_B64))
  $env:RCLONE_CONFIG=$conf
  & rclone version | Out-Null
  if($LASTEXITCODE -ne 0){throw 'rclone executable unavailable'}
  if($Mode -eq 'restore'){
    & rclone copyto "$remote/checkpoint.json" $manifestPath --drive-root-folder-id $rootId --retries 2 --log-level ERROR
    if($LASTEXITCODE -ne 0){
      Write-Host 'HFM_CACHE: checkpoint not yet available. First run will start with empty history.'
      $global:LASTEXITCODE=0
      return
    }
    $checkpoint=Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    if($checkpoint.schema_version -ne 1 -or $checkpoint.server -cne $server -or $checkpoint.symbol -cne $symbol){
      throw 'Broker tick checkpoint schema/server/symbol mismatch'
    }
    $entries=@($checkpoint.files)
    foreach($entry in $entries){
      $filename=[string]$entry.name
      $sha=[string]$entry.sha256
      if($filename -notmatch '^\d{6}\.tkc$' -or $sha -notmatch '^[0-9a-f]{64}$'){
        throw 'Unsafe checkpoint path or checksum'
      }
      $target=Join-Path $env:MT5_HOME "bases\$server\ticks\$symbol\$filename"
      New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
      if((Test-Path -LiteralPath $target) -and
         (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -eq $sha){
        Write-Host "HFM_CACHE: already restored $filename sha256_ok=true"
        continue
      }
      $tmp=Join-Path $work "$filename.download"
      & rclone copyto "$remote/months/$sha.tkc" $tmp --drive-root-folder-id $rootId --retries 3 --log-level ERROR
      if($LASTEXITCODE -ne 0){throw "Missing remote archive for $filename"}
      $actual=(Get-FileHash -LiteralPath $tmp -Algorithm SHA256).Hash.ToLowerInvariant()
      if($actual -cne $sha){throw "HFM monthly tick SHA256 mismatch during restore for $filename"}
      Move-Item -LiteralPath $tmp -Destination $target -Force
      Write-Host "HFM_CACHE_RESTORED month=$filename bytes=$($entry.bytes) sha256_ok=true"
    }
    Write-Host "HFM_CACHE_RESTORE_SUMMARY months=$($entries.Count) server=$server symbol=$symbol"
  }else{
    $old=@{}
    & rclone copyto "$remote/checkpoint.json" $manifestPath --drive-root-folder-id $rootId --retries 1 --log-level CRITICAL
    if($LASTEXITCODE -eq 0){
      $prev=Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
      if($prev.server -cne $server -or $prev.symbol -cne $symbol -or $prev.schema_version -ne 1){
        throw 'Existing HFM checkpoint identity mismatch'
      }
      foreach($record in @($prev.files)){$old[[string]$record.name]=$record}
    }
    $local=@(SourceFiles)
    if($local.Count -eq 0){
      Write-Host 'HFM_CACHE_SNAPSHOT: no verified .tkc archive present. Refusing empty checkpoint overwrite.'
      $global:LASTEXITCODE=0
      return
    }
    $records=@()
    foreach($file in $local){
      $sha=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
      $copy=Join-Path $work "$($file.Name).readback"
      # SHA-addressed immutable remote objects avoid partial overwrite of earlier runs.
      & rclone copyto $file.FullName "$remote/months/$sha.tkc" --drive-root-folder-id $rootId --immutable --retries 3 --log-level ERROR
      if($LASTEXITCODE -ne 0){throw "HFM cache archive upload failed for $($file.Name)"}
      & rclone copyto "$remote/months/$sha.tkc" $copy --drive-root-folder-id $rootId --retries 3 --log-level ERROR
      if($LASTEXITCODE -ne 0 -or (Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash.ToLowerInvariant() -cne $sha){
        throw "HFM cache readback checksum failed for $($file.Name)"
      }
      $records+= [ordered]@{name=$file.Name;sha256=$sha;bytes=[long]$file.Length}
      Write-Host "HFM_CACHE_BACKUP month=$($file.Name) bytes=$($file.Length) sha256_readback=true"
    }
    foreach($name in $old.Keys){
      if(@($records | Where-Object {$_.name -ceq $name}).Count -eq 0){
        $records+=$old[$name]
      }
    }
    WriteCheckpoint $records
    $version=Get-Date -Format 'yyyyMMddHHmmss'
    & rclone copyto $manifestPath "$remote/checkpoints/$version-$env:GITHUB_RUN_ID.json" --drive-root-folder-id $rootId --retries 3 --log-level ERROR
    if($LASTEXITCODE -ne 0){throw 'Versioned HFM checkpoint failed'}
    & rclone copyto $manifestPath "$remote/checkpoint.json" --drive-root-folder-id $rootId --retries 3 --log-level ERROR
    if($LASTEXITCODE -ne 0){throw 'Current HFM checkpoint publication failed'}
    Write-Host "HFM_CACHE_SNAPSHOT_SUMMARY months=$($records.Count) checkpoint_published=true"
  }
  $global:LASTEXITCODE=0
}finally{
  Remove-Item -LiteralPath $conf -Force -ErrorAction SilentlyContinue
  Remove-Item Env:\RCLONE_CONFIG,Env:\RCLONE_CONFIG_B64 -ErrorAction SilentlyContinue
}
