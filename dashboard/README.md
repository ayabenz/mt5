# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Install fixed research dependencies**

- Run terakhir: [#51814488883](https://github.com/ayabenz/mt5/actions/runs/51814488883) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-25T16:27:34Z` (UTC).
- Progress kampanye: **12 / 12**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_163ef37c312b3b3a33e6.json) | bounded\_fallback | trend\_pullback | 0.394 | -627.199 | 10.45% | 14 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_7323df268f8e9912268f.json) | bounded\_fallback | trend\_pullback | 0.451 | -505.433 | 10.98% | 12 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_c5b7196850e890cfe599.json) | bounded\_fallback | trend\_pullback | 0.459 | -625.544 | 10.43% | 16 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_94a5624219ca26013418.json) | bounded\_fallback | trend\_pullback | 0.660 | -394.691 | 10.37% | 18 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_a6aa9d0fa70b61fe8d2f.json) | bounded\_fallback | trend\_breakout | 0.737 | -192.823 | 11.00% | 11 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_ede34571bc2400ea44b2.json) | bounded\_fallback | trend\_breakout | 0.483 | -667.770 | 11.39% | 18 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_c4a8128b2936e322802c.json) | ai | trend\_pullback | 0.448 | -465.113 | 10.36% | 12 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_76b2d77cf6d5bc4678c0.json) | bounded\_fallback | trend\_breakout | 0.273 | -667.504 | 11.16% | 11 | DD stop |
| [9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_21beb1f3c863d2ee1146.json) | bounded\_fallback | trend\_pullback | 0.448 | -465.113 | 10.36% | 12 | DD stop |
| [10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_5456cad543e2517255e5.json) | bounded\_fallback | trend\_breakout | 0.428 | -626.780 | 11.12% | 15 | DD stop |
| [11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_fe92aff98afdd17dbf37.json) | bounded\_fallback | trend\_pullback | 0.307 | -632.052 | 10.53% | 12 | DD stop |
| [12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_cb46e3a0e02dfe26b1cc.json) | bounded\_fallback | trend\_breakout | 0.468 | -441.992 | 10.34% | 11 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_cb46e3a0e02dfe26b1cc.json) — `trend\_breakout`.

- BUY RSI: **54–68**; SELL RSI: **32–46**.
- Minimum body: **0.6**; relative volume: **0.0**; trend separation/ATR: **0.1**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate after AI outage; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.737**, eksperimen [#5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_a6aa9d0fa70b61fe8d2f.json).
- Kandidat PF tertinggi: **11 transaksi**, net **Rp-192.823**, max DD **11.00%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Berhenti pada batas 12/12. Audit expectancy, biaya, drawdown, dan sumber data sebelum kampanye baru.**

## Errors — kegagalan dan pemulihan

- [Run #51814306258](https://github.com/ayabenz/mt5/actions/runs/51814306258) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.

## Links

- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)
- [Semua hasil eksperimen](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_experiments_risk2_dailydd5)
- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)
- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)

---

Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.
