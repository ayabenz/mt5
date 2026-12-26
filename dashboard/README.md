# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose**

- Run terakhir: [#51896208537](https://github.com/ayabenz/mt5/actions/runs/51896208537) — `queued` / `belum selesai`.
- Waktu mulai run: `2026-12-26T04:23:03Z` (UTC).
- Generasi saat ini: **11**, progress **12 / 12**; selesai pada generasi sebelumnya: **120**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_a2930fa58dbac0f50541.json) | bounded\_fallback | channel\_breakout\_12 | 0.831 | -237.428 | 10.95% | 23 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_6afcee57fbc24bc21116.json) | bounded\_fallback | channel\_breakout\_12 | 0.147 | -688.716 | 11.52% | 9 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_dc668748512963f679b1.json) | bounded\_fallback | trend\_retest | 0.185 | -647.961 | 10.80% | 9 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_b57d1af752c346cae9cf.json) | bounded\_fallback | trend\_retest | 0.417 | -611.368 | 10.92% | 14 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_2cad851047ffc95932d6.json) | ai | expression\_v1 | 0.000 | -606.482 | 10.11% | 7 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_48600eb68ea8a6c6cc02.json) | ai | expression\_v1 | 1.428 | 375.955 | 10.79% | 14 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_d5bc0d2afb525c49a82a.json) | ai | expression\_v1 | 0.431 | -531.018 | 10.75% | 12 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_da2191a7fe815442fd50.json) | bounded\_fallback | trend\_retest | 0.112 | -620.971 | 10.35% | 8 | DD stop |
| [9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_000332a2fdf3550a5e48.json) | bounded\_fallback | trend\_retest | 0.409 | -630.205 | 10.50% | 15 | DD stop |
| [10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_62652fda7ad9e64f182a.json) | bounded\_fallback | channel\_breakout\_6 | 0.121 | -641.423 | 10.69% | 8 | DD stop |
| [11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_e0fd731333ec91642907.json) | bounded\_fallback | channel\_breakout\_12 | 0.389 | -479.737 | 10.28% | 11 | DD stop |
| [12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_150674113cebace74248.json) | bounded\_fallback | trend\_impulse | 0.520 | -588.688 | 10.11% | 17 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_150674113cebace74248.json) — `trend\_impulse`.

- BUY RSI: **52–70**; SELL RSI: **30–48**.
- Minimum body: **0.0**; relative volume: **1.2**; trend separation/ATR: **0.1**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Reviewed bounded legacy fallback; not a proven profitable signal.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.305**; transaksi: **17**.
- Exit: stop **12**; take **5**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.311**, net **Rp-536.783**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **532**; PF: **0.622**; average realized R: **-0.256**.
- Observed max drawdown: **13.02%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **1.428**, eksperimen [#6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_48600eb68ea8a6c6cc02.json).
- Kandidat PF tertinggi: **14 transaksi**, net **Rp375.955**, max DD **10.79%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Audit expectancy dan robustness, lalu segera mulai generasi berikutnya jika hipotesis baru yang valid tersedia; tidak ada batas satu kampanye per hari.**

## Errors — kegagalan dan pemulihan

- Tidak ada run berstatus `failure` dalam hingga 20 run Strategy Lab terbaru yang diperiksa.
- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.

## Links

- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)
- [Audit antar-generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_campaigns/audits)
- [Semua hasil eksperimen dan generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research)
- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)
- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)

---

Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.
