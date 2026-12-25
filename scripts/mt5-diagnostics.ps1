param([Parameter(Mandatory=$true)][string]$TerminalHome)
$ErrorActionPreference='Stop'
# Print only aggregate diagnostics: never raw journal lines, login IDs, paths or credentials.
$paths=@(
    (Join-Path $TerminalHome 'logs'),
    (Join-Path $TerminalHome 'Tester\logs'),
    (Join-Path $TerminalHome 'MQL5\Logs')
)
$reports=@(Get-ChildItem -LiteralPath $TerminalHome -Filter '*.htm' -File -ErrorAction SilentlyContinue)
$reports+=@(Get-ChildItem -LiteralPath $TerminalHome -Filter '*.html' -File -ErrorAction SilentlyContinue)
Write-Host "MT5 diagnostic: terminal_reports=$($reports.Count)"
$allLogs=@()
foreach($p in $paths) {
    if(Test-Path -LiteralPath $p) {
        $allLogs+=@(Get-ChildItem -LiteralPath $p -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in @('.log','.txt') } | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 2)
    }
}
$testerDir=Join-Path $TerminalHome 'Tester'
if(Test-Path -LiteralPath $testerDir) {
    $agents=@(Get-ChildItem -LiteralPath $testerDir -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'Agent*' } | Select-Object -First 8)
    foreach($agent in $agents) {
        $logdir=Join-Path $agent.FullName 'logs'
        if(Test-Path -LiteralPath $logdir) {
            $allLogs+=@(Get-ChildItem -LiteralPath $logdir -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1)
        }
    }
}
$patterns=[ordered]@{
  authorization='(?i)authoriz|invalid account|login failed|authentication'
  connection='(?i)connect|network|server|disconnected|no connection'
  history='(?i)history|download|sync|tick|minute'
  symbol='(?i)symbol|unknown instrument|XAUUSD|GOLD'
  tester='(?i)tester|testing|agent|report|expert'
  error='(?i)error|failed|invalid|cannot|timeout'
}
$counts=[ordered]@{}
foreach($kind in $patterns.Keys){$counts[$kind]=0}
foreach($file in ($allLogs | Sort-Object FullName -Unique)){
    try {
        $data=Get-Content -LiteralPath $file.FullName -Tail 500 -ErrorAction Stop
        foreach($line in $data){
            foreach($kind in $patterns.Keys){if($line -match $patterns[$kind]){$counts[$kind]++}}
        }
    } catch { Write-Host 'MT5 diagnostic: a journal was inaccessible' }
}
Write-Host "MT5 diagnostic: journal_files=$(@($allLogs | Sort-Object FullName -Unique).Count)"
foreach($kind in $counts.Keys){Write-Host "MT5 diagnostic: category=$kind matching_lines=$($counts[$kind])"}
Write-Host 'MT5 diagnostic: counts are indicators only; raw account and connection journal lines intentionally omitted.'
