# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Install fixed research dependencies**

- Run terakhir: [#51905965496](https://github.com/ayabenz/mt5/actions/runs/51905965496) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-26T05:57:04Z` (UTC).
- Generasi saat ini: **14**, progress **7 / 12**; selesai pada generasi sebelumnya: **156**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_679bf6cd6a819a78c07e.json) | bounded\_fallback | trend\_retest | 0.387 | -601.307 | 10.02% | 13 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_c790a52a88a59d5a296e.json) | bounded\_fallback | channel\_breakout\_12 | 0.141 | -660.644 | 11.01% | 9 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_9073734556dc0210e9c7.json) | bounded\_fallback | channel\_breakout\_12 | 0.000 | -612.435 | 10.21% | 6 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_4250ad7e5380e047932e.json) | bounded\_fallback | trend\_retest | 0.264 | -637.761 | 10.63% | 11 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_d7c8d20656d91dd3b9e8.json) | bounded\_fallback | channel\_breakout\_6 | 0.129 | -594.701 | 11.21% | 8 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_2b134b6c07f0e87c1b63.json) | bounded\_fallback | channel\_breakout\_12 | 0.593 | -580.554 | 10.09% | 22 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_ef37a3ae4165fd52897b.json) | bounded\_fallback | trend\_impulse | 0.298 | -591.898 | 10.17% | 10 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_ef37a3ae4165fd52897b.json) — `trend\_impulse`.

- BUY RSI: **52–70**; SELL RSI: **30–48**.
- Minimum body: **0.0**; relative volume: **0.0**; trend separation/ATR: **0.0**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Reviewed bounded legacy fallback; not a proven profitable signal.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.524**; transaksi: **10**.
- Exit: stop **8**; take **2**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.297**, net **Rp-574.014**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **1209**; PF: **0.626**; average realized R: **-0.248**.
- Observed max drawdown: **26.57%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.593**, eksperimen [#6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_2b134b6c07f0e87c1b63.json).
- Kandidat PF tertinggi: **22 transaksi**, net **Rp-580.554**, max DD **10.09%**.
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
