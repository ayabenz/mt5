# Frozen strategy validation gate

Training candidates are not profitable EAs. A candidate advances only if its *frozen* continuous training report has PF >=1.5, at least 300 trades, net PnL >0, max estimated equity DD <=10%, and no total-DD halt. These criteria are necessary but not sufficient.

If such a candidate appears in autonomous research, its published JSON identity is passed to a separate read-only validation workflow. The workflow re-fetches immutable training evidence, verifies the exact candidate, reads verified 2025/2026 Dukascopy data, uses only dates 2025-05-01 through 2026-01-31 for signals/trades, and publishes an independent JSON report without changing parameters. The 2026 Parquet archive must be loaded to extract January 2026; all observations from February 2026 onward are dropped before indicator construction or trade evaluation. No holdout performance informs candidate selection.

The validation report does not approve an EA. MT5 real tick parity, high-impact USD news, commission/swap/margin, slippage, independent holdout protocol, and forward demo trading remain separate required gates. Model output cannot bypass these gates or place real orders.
