# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Install fixed research dependencies**

- Run terakhir: [#51871878001](https://github.com/ayabenz/mt5/actions/runs/51871878001) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-26T00:37:06Z` (UTC).
- Generasi saat ini: **7**, progress **2 / 12**; selesai pada generasi sebelumnya: **72**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_b73d90c75734e77b2f1b.json) | bounded\_fallback | channel\_breakout\_6 | 0.143 | -528.330 | 10.12% | 7 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_3b612d419969a0f8b42f.json) | bounded\_fallback | trend\_impulse | 0.587 | -449.073 | 11.20% | 16 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_3b612d419969a0f8b42f.json) — `trend\_impulse`.

- BUY RSI: **52–70**; SELL RSI: **30–48**.
- Minimum body: **0.0**; relative volume: **1.2**; trend separation/ATR: **0.25**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate informed by negative replay families; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.262**; transaksi: **16**.
- Exit: stop **11**; take **5**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.369**, net **Rp-414.176**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **466**; PF: **0.609**; average realized R: **-0.267**.
- Observed max drawdown: **12.20%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.587**, eksperimen [#2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_3b612d419969a0f8b42f.json).
- Kandidat PF tertinggi: **16 transaksi**, net **Rp-449.073**, max DD **11.20%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Selesaikan job berjalan, verifikasi hasil, lalu lanjut hanya jika masih ada slot.**

## Errors — kegagalan dan pemulihan

- [Run #51844506530](https://github.com/ayabenz/mt5/actions/runs/51844506530) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.

## Links

- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)
- [Audit antar-generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_campaigns/audits)
- [Semua hasil eksperimen dan generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research)
- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)
- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)

---

Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.
