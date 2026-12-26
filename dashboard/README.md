# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Install fixed research dependencies**

- Run terakhir: [#51891830359](https://github.com/ayabenz/mt5/actions/runs/51891830359) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-26T03:41:13Z` (UTC).
- Generasi saat ini: **10**, progress **12 / 12**; selesai pada generasi sebelumnya: **108**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_6ad789e89a171ee56b9d.json) | bounded\_fallback | expression\_v1 | 1.031 | 42.921 | 10.03% | 22 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_d3ce6aa5d850bf0259b0.json) | bounded\_fallback | expression\_v1 | 0.295 | -632.068 | 10.53% | 11 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_a60acf1404403e86da71.json) | bounded\_fallback | expression\_v1 | 0.497 | -370.426 | 10.62% | 9 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_8e36f5efcdf97295afce.json) | bounded\_fallback | expression\_v1 | 0.611 | -636.214 | 10.74% | 27 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_f755278f6f9d54a07806.json) | bounded\_fallback | expression\_v1 | 0.705 | -273.709 | 10.89% | 14 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_ed739139d9fac10330ff.json) | bounded\_fallback | channel\_breakout\_6 | 0.410 | -640.153 | 10.67% | 15 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_14eff181f609b61e11b2.json) | bounded\_fallback | trend\_retest | 0.000 | -633.026 | 10.55% | 7 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_dfd44b08b7ec53121ebd.json) | bounded\_fallback | trend\_retest | 0.477 | -603.106 | 10.05% | 16 | DD stop |
| [9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_675e430370e81cc8baf4.json) | bounded\_fallback | trend\_impulse | 0.182 | -593.888 | 10.16% | 8 | DD stop |
| [10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_b806abd2fcadd2278436.json) | bounded\_fallback | channel\_breakout\_12 | 0.144 | -648.672 | 10.81% | 9 | DD stop |
| [11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_f995ce2b1edcd88eb6a4.json) | bounded\_fallback | channel\_breakout\_6 | 0.000 | -611.524 | 10.19% | 6 | DD stop |
| [12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_52ed251735a985c4d034.json) | bounded\_fallback | trend\_retest | 0.000 | -624.560 | 10.41% | 7 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_52ed251735a985c4d034.json) — `trend\_retest`.

- BUY RSI: **52–70**; SELL RSI: **30–48**.
- Minimum body: **0.0**; relative volume: **0.0**; trend separation/ATR: **0.0**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Reviewed bounded legacy fallback; not a proven profitable signal.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-1.000**; transaksi: **7**.
- Exit: stop **7**; take **0**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.000**, net **Rp-612.183**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **1302**; PF: **0.591**; average realized R: **-0.279**.
- Observed max drawdown: **30.48%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **1.031**, eksperimen [#1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_6ad789e89a171ee56b9d.json).
- Kandidat PF tertinggi: **22 transaksi**, net **Rp42.921**, max DD **10.03%**.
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
