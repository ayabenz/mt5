# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: queued**

- Run terakhir: [#51893648548](https://github.com/ayabenz/mt5/actions/runs/51893648548) — `pending` / `belum selesai`.
- Waktu mulai run: `2026-12-26T03:59:01Z` (UTC).
- Generasi saat ini: **11**, progress **4 / 12**; selesai pada generasi sebelumnya: **120**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_a2930fa58dbac0f50541.json) | bounded\_fallback | channel\_breakout\_12 | 0.831 | -237.428 | 10.95% | 23 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_6afcee57fbc24bc21116.json) | bounded\_fallback | channel\_breakout\_12 | 0.147 | -688.716 | 11.52% | 9 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_dc668748512963f679b1.json) | bounded\_fallback | trend\_retest | 0.185 | -647.961 | 10.80% | 9 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_b57d1af752c346cae9cf.json) | bounded\_fallback | trend\_retest | 0.417 | -611.368 | 10.92% | 14 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_b57d1af752c346cae9cf.json) — `trend\_retest`.

- BUY RSI: **56–72**; SELL RSI: **28–44**.
- Minimum body: **0.6**; relative volume: **1.0**; trend separation/ATR: **0.1**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Reviewed bounded legacy fallback; not a proven profitable signal.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.494**; transaksi: **14**.
- Exit: stop **11**; take **3**.
- Exit pada entry bar: **1**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered, entry\_minute\_exit\_microstructure\_sensitive.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.312**, net **Rp-649.656**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **315**; PF: **0.655**; average realized R: **-0.230**.
- Observed max drawdown: **7.50%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.831**, eksperimen [#1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_a2930fa58dbac0f50541.json).
- Kandidat PF tertinggi: **23 transaksi**, net **Rp-237.428**, max DD **10.95%**.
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
