param(
    [Parameter(Mandatory=$true)][string]$ReportPath,
    [Parameter(Mandatory=$true)][string]$Stage,
    [Parameter(Mandatory=$true)][string]$Symbol,
    [Parameter(Mandatory=$true)][string]$OutPath
)
$ErrorActionPreference='Stop'
# Strict allowlist extraction: never export raw HTML, account/login/server fields,
# report tables, trade rows, paths, URLs, terminal journals, or broker credentials.
if (!(Test-Path -LiteralPath $ReportPath -PathType Leaf)) { throw 'Tester HTML report not found' }
if ((Get-Item -LiteralPath $ReportPath).Length -lt 1000) { throw 'Tester report too small' }
$raw=Get-Content -LiteralPath $ReportPath -Raw
if ([string]::IsNullOrWhiteSpace($raw)) { throw 'Tester report is empty' }
$rxOpts=[System.Text.RegularExpressions.RegexOptions]::IgnoreCase -bor [System.Text.RegularExpressions.RegexOptions]::Singleline
$cellRx=[regex]::new('<t[dh]\b[^>]*>(.*?)</t[dh]>', $rxOpts)
$cells=@()
foreach($m in $cellRx.Matches($raw)) {
    $plain=[regex]::Replace($m.Groups[1].Value,'<[^>]+>',' ')
    $plain=[System.Net.WebUtility]::HtmlDecode($plain)
    $plain=($plain -replace '[\u00a0\s]+',' ').Trim()
    $cells+= $plain
}
# Label/value pairs are matched by exact whitelisted English MT5 labels, never
# by loose substrings (e.g. balance/account identifiers).
$definitions=[ordered]@{
  history_quality='History Quality'
  bars='Bars'
  ticks='Ticks'
  symbols='Symbols'
  total_trades='Total Trades'
  total_deals='Total Deals'
  total_net_profit='Total Net Profit'
  gross_profit='Gross Profit'
  gross_loss='Gross Loss'
  profit_factor='Profit Factor'
  expected_payoff='Expected Payoff'
  recovery_factor='Recovery Factor'
  sharpe_ratio='Sharpe Ratio'
  balance_drawdown_maximal='Balance Drawdown Maximal'
  equity_drawdown_maximal='Equity Drawdown Maximal'
  balance_drawdown_relative='Balance Drawdown Relative'
  equity_drawdown_relative='Equity Drawdown Relative'
  short_trades='Short Trades (won %)'
  long_trades='Long Trades (won %)'
  profit_trades='Profit Trades (% of total)'
  loss_trades='Loss Trades (% of total)'
}
$metrics=[ordered]@{}
foreach($key in $definitions.Keys) {
    $label=$definitions[$key]
    $found=$false
    for($i=0; $i -lt ($cells.Count-1); ++$i) {
        if ($cells[$i].TrimEnd(':') -ceq $label) {
            $v=$cells[$i+1]
            # A small, bounded numeric grammar prevents disclosure of arbitrary report text.
            # Keep signed decimals, count, percentage, ratio; do not parse free-form strings.
            if ($v.Length -le 96 -and $v -match '^[+\-]?\d[\d.,\s]*\s*(?:%|\([\d.,\s%+\-]+\))?$') {
                $metrics[$key]=$v.Trim()
                $found=$true
            }
            break
        }
    }
}
$out=[ordered]@{
    schema_version=1
    stage=$Stage
    symbol=$Symbol
    report_exists=$true
    html_bytes=(Get-Item -LiteralPath $ReportPath).Length
    parsed_metrics_count=$metrics.Count
    metrics=$metrics
    tick_model_requested=($Stage -ne 'diagnostic')
    tick_model_confirmed=$false
    tick_model_confirmation_note='A tester HTML report alone does not verify broker real-tick provenance or full tick coverage.'
    news_filter_validated=$false
    performance_validated=$false
    parser_status= $(if($metrics.Count -ge 3){'partial_metrics_extracted'}else{'insufficient_supported_metrics'})
}
New-Item -ItemType Directory -Path (Split-Path -Parent $OutPath) -Force | Out-Null
$out | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $OutPath -Encoding utf8
# No metric values are echoed into workflow logs; JSON is the only public output.
Write-Host "Tester report extraction: parsed_metric_fields=$($metrics.Count); report_bytes=$($out.html_bytes); status=$($out.parser_status); tick_provenance_unverified=true"
