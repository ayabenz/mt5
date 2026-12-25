# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Verify guardrails**

- Run terakhir: [#51839053141](https://github.com/ayabenz/mt5/actions/runs/51839053141) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-25T19:50:02Z` (UTC).
- Generasi saat ini: **5**, progress **12 / 12**; selesai pada generasi sebelumnya: **48**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_9e0d48930b41def2c298.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.573 | -281.387 | 10.33% | 9 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_3c7a20271b1ed02c1f5a.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.795 | -138.053 | 10.30% | 10 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_dd2c5a8b01df5369ee4f.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.747 | -329.741 | 10.82% | 20 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_97fa9e910d32b8d4dd28.json) | bounded\_fallback | liquidity\_sweep\_reversal | 0.548 | -643.818 | 10.73% | 21 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_806e416c75637313d9d7.json) | bounded\_fallback | liquidity\_sweep\_reversal | 0.193 | -633.635 | 10.56% | 9 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_e14b48a161dcb028921b.json) | bounded\_fallback | liquidity\_sweep\_reversal | 0.314 | -635.915 | 10.60% | 12 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_e668678e70692e5e23d1.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.947 | -72.881 | 10.63% | 22 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_1f663c6769f1e590769b.json) | bounded\_fallback | liquidity\_sweep\_reversal | 0.223 | -430.985 | 10.42% | 7 | DD stop |
| [9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_d45cd80fbb5788d6daac.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.900 | -137.801 | 11.61% | 22 | DD stop |
| [10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_a47a328cf0c9f1ec7926.json) | bounded\_fallback | liquidity\_sweep\_reversal | 0.223 | -430.985 | 10.42% | 7 | DD stop |
| [11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_6fa88dccebd224a800b7.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.443 | -511.837 | 11.52% | 12 | DD stop |
| [12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_65b4ca2a5cc51b6ef887.json) | bounded\_fallback | liquidity\_sweep\_reversal | 0.422 | -444.371 | 10.83% | 10 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_65b4ca2a5cc51b6ef887.json) — `liquidity\_sweep\_reversal`.

- BUY RSI: **52–70**; SELL RSI: **30–48**.
- Minimum body: **0.4**; relative volume: **0.0**; trend separation/ATR: **0.25**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate after AI outage; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.555**; transaksi: **10**.
- Exit: stop **8**; take **2**.
- Exit pada entry bar: **1**; gap stop: **1**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered, entry\_minute\_exit\_microstructure\_sensitive.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.305**, net **Rp-534.540**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **65**; PF: **0.458**; average realized R: **-0.425**.
- Observed max drawdown: **3.00%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.947**, eksperimen [#7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_e668678e70692e5e23d1.json).
- Kandidat PF tertinggi: **22 transaksi**, net **Rp-72.881**, max DD **10.63%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Audit expectancy dan robustness, lalu segera mulai generasi berikutnya jika hipotesis baru yang valid tersedia; tidak ada batas satu kampanye per hari.**

## Errors — kegagalan dan pemulihan

- [Run #51838400137](https://github.com/ayabenz/mt5/actions/runs/51838400137) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- [Run #51836148452](https://github.com/ayabenz/mt5/actions/runs/51836148452) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.

## Links

- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)
- [Audit antar-generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_campaigns/audits)
- [Semua hasil eksperimen dan generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research)
- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)
- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)

---

Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.
