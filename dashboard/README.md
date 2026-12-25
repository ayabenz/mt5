# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Propose one bounded strategy hypothesis**

- Run terakhir: [#51840872432](https://github.com/ayabenz/mt5/actions/runs/51840872432) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-25T20:05:33Z` (UTC).
- Generasi saat ini: **6**, progress **6 / 12**; selesai pada generasi sebelumnya: **60**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_e738aed34c85d467fcf1.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.763 | -204.001 | 10.18% | 13 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_2807bdae6b90aca72b56.json) | bounded\_fallback | trend\_impulse | 0.596 | -551.755 | 11.58% | 19 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_b2f77a9db55a1994690e.json) | bounded\_fallback | channel\_breakout\_6 | 0.149 | -676.722 | 11.32% | 9 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_9fb8053b8e27b2417c41.json) | bounded\_fallback | channel\_breakout\_12 | 0.144 | -648.672 | 10.81% | 9 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_8ae598605b2560eed544.json) | bounded\_fallback | liquidity\_sweep\_reversal | 0.359 | -539.653 | 11.40% | 10 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_39dded53ad564e9b84bf.json) | bounded\_fallback | trend\_impulse | 0.466 | -440.731 | 11.51% | 11 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_39dded53ad564e9b84bf.json) — `trend\_impulse`.

- BUY RSI: **56–72**; SELL RSI: **28–44**.
- Minimum body: **0.4**; relative volume: **0.0**; trend separation/ATR: **0.0**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate after AI outage; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.359**; transaksi: **11**.
- Exit: stop **8**; take **3**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.290**, net **Rp-593.596**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **1186**; PF: **0.638**; average realized R: **-0.241**.
- Observed max drawdown: **25.01%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.763**, eksperimen [#1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_e738aed34c85d467fcf1.json).
- Kandidat PF tertinggi: **13 transaksi**, net **Rp-204.001**, max DD **10.18%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Selesaikan job berjalan, verifikasi hasil, lalu lanjut hanya jika masih ada slot.**

## Errors — kegagalan dan pemulihan

- [Run #51838400137](https://github.com/ayabenz/mt5/actions/runs/51838400137) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.

## Links

- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)
- [Audit antar-generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_campaigns/audits)
- [Semua hasil eksperimen dan generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research)
- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)
- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)

---

Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.
