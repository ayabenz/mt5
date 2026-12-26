# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Install fixed research dependencies**

- Run terakhir: [#51899973934](https://github.com/ayabenz/mt5/actions/runs/51899973934) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-26T04:59:37Z` (UTC).
- Generasi saat ini: **12**, progress **12 / 12**; selesai pada generasi sebelumnya: **132**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_4a43a2287285dde3b826.json) | bounded\_fallback | trend\_retest | 0.412 | -623.917 | 10.40% | 14 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_9d961a48a759c9c1fac7.json) | bounded\_fallback | trend\_retest | 0.000 | -655.074 | 10.92% | 7 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_565ade00688118f0753d.json) | bounded\_fallback | channel\_breakout\_6 | 0.000 | -611.527 | 10.19% | 6 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_23644f97375abadc2d12.json) | ai | expression\_v1 | 0.000 | -679.414 | 11.32% | 7 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_4595434d9e9a283df1ed.json) | ai | expression\_v1 | 0.000 | -617.976 | 10.30% | 7 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_afaf7beb6581b79b09c7.json) | ai | expression\_v1 | 0.248 | -530.412 | 10.23% | 9 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_56f4837c45fd351c3edc.json) | bounded\_fallback | expression\_v1 | 0.479 | -679.151 | 11.32% | 19 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_4b1f84b8bf3cb83dffe2.json) | bounded\_fallback | expression\_v1 | 0.331 | -382.779 | 10.93% | 7 | DD stop |
| [9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_f59a7636dfead2c27fbf.json) | bounded\_fallback | expression\_v1 | 0.920 | -221.869 | 10.54% | 52 | DD stop |
| [10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_b3e463b81df5dacd1207.json) | bounded\_fallback | trend\_retest | 0.362 | -605.908 | 10.10% | 13 | DD stop |
| [11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_0541ac98d3b2c6b6a9ae.json) | bounded\_fallback | trend\_retest | 0.000 | -622.094 | 10.37% | 7 | DD stop |
| [12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_82e9a05fec0da52b5d58.json) | bounded\_fallback | trend\_impulse | 0.309 | -594.882 | 10.18% | 10 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_82e9a05fec0da52b5d58.json) — `trend\_impulse`.

- BUY RSI: **56–72**; SELL RSI: **28–44**.
- Minimum body: **0.6**; relative volume: **0.0**; trend separation/ATR: **0.1**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Reviewed bounded legacy fallback; not a proven profitable signal.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.532**; transaksi: **10**.
- Exit: stop **8**; take **2**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.168**, net **Rp-632.588**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **1042**; PF: **0.655**; average realized R: **-0.228**.
- Observed max drawdown: **21.35%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.920**, eksperimen [#9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_f59a7636dfead2c27fbf.json).
- Kandidat PF tertinggi: **52 transaksi**, net **Rp-221.869**, max DD **10.54%**.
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
