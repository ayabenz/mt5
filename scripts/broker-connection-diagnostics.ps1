param([Parameter(Mandatory=$true)][string]$TerminalHome)
$ErrorActionPreference='Stop'
# Read-only network/config diagnostics. No account ID/password/server journal raw text is printed.
$configDir=Join-Path $TerminalHome 'Config'
$serverDatabase=Join-Path $configDir 'servers.dat'
$serverDatabaseAlt=Join-Path $TerminalHome 'config\servers.dat'
$serverDbExists=(Test-Path -LiteralPath $serverDatabase -PathType Leaf) -or (Test-Path -LiteralPath $serverDatabaseAlt -PathType Leaf)
Write-Host "Broker discovery: servers_dat_present=$serverDbExists (presence alone does not confirm HFM Demo 4)"
# HFM public help lists HFMarketsGlobal-Demo endpoints on port 1950.
# These are NOT asserted to be endpoints of HFMarketsGlobal-Demo 4.
$hosts=@('mt5-asia1.dcglobalfarm.com','mt5-europe1.dcglobalfarm.com')
foreach($hostName in $hosts){
  $dns=$false
  $tcp=$false
  try {
    $addresses=[System.Net.Dns]::GetHostAddresses($hostName)
    $dns=(@($addresses).Count -gt 0)
    if($dns) {
      $client=[System.Net.Sockets.TcpClient]::new()
      try {
        $attempt=$client.BeginConnect($hostName,1950,$null,$null)
        try { $tcp=$attempt.AsyncWaitHandle.WaitOne(3000,$false) -and $client.Connected }
        finally { $attempt.AsyncWaitHandle.Close() }
        if($tcp) { $client.EndConnect($attempt) }
      } finally { $client.Dispose() }
    }
  } catch { $tcp=$false }
  Write-Host "HFM public Demo endpoint: dns_resolved=$dns tcp_1950_reachable=$tcp (not a Demo 4 login test)"
}
$logDirs=@((Join-Path $TerminalHome 'logs'),(Join-Path $TerminalHome 'MQL5\Logs'))
$files=@()
foreach($folder in $logDirs) {
  if(Test-Path -LiteralPath $folder -PathType Container) {
     $files+=@(Get-ChildItem -LiteralPath $folder -File -ErrorAction SilentlyContinue | Where-Object {$_.Extension -eq '.log'} | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 2)
  }
}
# Match known categories without printing source lines or numbers; keywords cannot guarantee actual cause.
$categories=[ordered]@{
  invalid_account='(?i)invalid account|account is invalid'
  authorization_failed='(?i)authorization failed|login failed|invalid password|authorization error'
  server_not_found='(?i)server not found|no such server|unknown server'
  no_connection='(?i)no connection|connection failed|disconnected|connection lost'
  network_problem='(?i)network problem|network error|connect failed|timeout'
}
$counts=[ordered]@{}
foreach($k in $categories.Keys){$counts[$k]=0}
foreach($file in ($files | Sort-Object FullName -Unique)) {
  try {
    foreach($line in (Get-Content -LiteralPath $file.FullName -Tail 1000 -ErrorAction Stop)) {
      foreach($k in $categories.Keys) { if($line -match $categories[$k]) { $counts[$k]++ } }
    }
  } catch { Write-Host 'Broker journal scan: inaccessible log ignored.' }
}
Write-Host "Broker journal scan: scanned_files=$(@($files | Sort-Object FullName -Unique).Count)"
foreach($k in $counts.Keys){Write-Host "Broker journal category: $k=$($counts[$k])"}
