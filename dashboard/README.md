# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose**

- Run terakhir: [#51902795510](https://github.com/ayabenz/mt5/actions/runs/51902795510) — `queued` / `belum selesai`.
- Waktu mulai run: `2026-12-26T05:26:05Z` (UTC).
- Generasi saat ini: **13**, progress **8 / 12**; selesai pada generasi sebelumnya: **144**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_53151f715217bd94fad5.json) | bounded\_fallback | channel\_breakout\_6 | 0.406 | -651.002 | 10.85% | 15 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_c0e38746d9991a37c991.json) | bounded\_fallback | trend\_impulse | 0.774 | -320.617 | 11.24% | 22 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_9967bdad9d74865f609e.json) | bounded\_fallback | trend\_retest | 0.000 | -629.242 | 10.49% | 7 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_a0ca3a1de87d0d4861e6.json) | bounded\_fallback | trend\_impulse | 0.298 | -591.898 | 10.17% | 10 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_82e7b59e44d75a2f9f13.json) | bounded\_fallback | channel\_breakout\_6 | 0.000 | -605.911 | 10.10% | 6 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_292dee7807f6c200f056.json) | bounded\_fallback | trend\_impulse | 0.178 | -611.528 | 10.19% | 8 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_000670a911e08407db86.json) | bounded\_fallback | channel\_breakout\_6 | 0.000 | -602.619 | 10.04% | 6 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_039b5544c44f9a450b40.json) | bounded\_fallback | channel\_breakout\_12 | 0.606 | -618.255 | 10.30% | 25 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_039b5544c44f9a450b40.json) — `channel\_breakout\_12`.

- BUY RSI: **54–68**; SELL RSI: **32–46**.
- Minimum body: **0.0**; relative volume: **1.0**; trend separation/ATR: **0.25**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Reviewed bounded legacy fallback; not a proven profitable signal.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.243**; transaksi: **25**.
- Exit: stop **17**; take **8**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.563**, net **Rp-621.031**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **576**; PF: **0.618**; average realized R: **-0.260**.
- Observed max drawdown: **14.14%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.774**, eksperimen [#2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_c0e38746d9991a37c991.json).
- Kandidat PF tertinggi: **22 transaksi**, net **Rp-320.617**, max DD **11.24%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Selesaikan job berjalan, verifikasi hasil, lalu lanjut hanya jika masih ada slot.**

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
