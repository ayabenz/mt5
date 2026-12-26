# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Propose one bounded strategy hypothesis**

- Run terakhir: [#51888015860](https://github.com/ayabenz/mt5/actions/runs/51888015860) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-26T03:05:49Z` (UTC).
- Generasi saat ini: **9**, progress **12 / 12**; selesai pada generasi sebelumnya: **96**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_0b6c79f8e6ed8661e81c.json) | bounded\_fallback | channel\_breakout\_12 | 0.000 | -619.926 | 10.33% | 7 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_1f1befb1b257dc33f4f5.json) | bounded\_fallback | trend\_retest | 0.156 | -638.766 | 10.65% | 9 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_35c0631f74fb2f11aef1.json) | bounded\_fallback | trend\_impulse | 0.463 | -584.501 | 10.04% | 15 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_b3b2ff5f86b187c44075.json) | bounded\_fallback | trend\_retest | 0.156 | -638.766 | 10.65% | 9 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_323caa2243767420add9.json) | bounded\_fallback | trend\_impulse | 0.455 | -602.647 | 10.35% | 15 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_ecc73c468e6fa77de82a.json) | bounded\_fallback | trend\_retest | 0.146 | -689.779 | 11.50% | 9 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_1b07b88b4b253f8fae87.json) | bounded\_fallback | trend\_retest | 0.312 | -675.377 | 11.26% | 13 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_e70a9eecfea6533190ad.json) | bounded\_fallback | channel\_breakout\_12 | 0.000 | -636.099 | 10.60% | 7 | DD stop |
| [9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_18a2548f055ff8bb6e98.json) | bounded\_fallback | channel\_breakout\_6 | 0.160 | -569.649 | 10.21% | 8 | DD stop |
| [10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_2278837b79fe180ed3ff.json) | bounded\_fallback | channel\_breakout\_6 | 0.257 | -605.601 | 10.09% | 10 | DD stop |
| [11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_de0346299a072c7aac58.json) | bounded\_fallback | channel\_breakout\_6 | 0.508 | -425.008 | 10.06% | 13 | DD stop |
| [12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_1c3c32d311e2d5386707.json) | bounded\_fallback | trend\_retest | 0.000 | -623.461 | 10.39% | 6 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_1c3c32d311e2d5386707.json) — `trend\_retest`.

- BUY RSI: **56–72**; SELL RSI: **28–44**.
- Minimum body: **0.0**; relative volume: **1.0**; trend separation/ATR: **0.0**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate informed by negative replay families; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-1.000**; transaksi: **6**.
- Exit: stop **6**; take **0**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.000**, net **Rp-685.708**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **573**; PF: **0.606**; average realized R: **-0.266**.
- Observed max drawdown: **14.28%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.508**, eksperimen [#11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_de0346299a072c7aac58.json).
- Kandidat PF tertinggi: **13 transaksi**, net **Rp-425.008**, max DD **10.06%**.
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
