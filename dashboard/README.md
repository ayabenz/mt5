# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Install fixed research dependencies**

- Run terakhir: [#51828386924](https://github.com/ayabenz/mt5/actions/runs/51828386924) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-25T18:21:13Z` (UTC).
- Generasi saat ini: **3**, progress **1 / 12**; selesai pada generasi sebelumnya: **24**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_bfbec40fad69fe519cee.json) | bounded\_fallback | channel\_breakout\_12 | 0.658 | -333.910 | 10.32% | 15 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_bfbec40fad69fe519cee.json) — `channel\_breakout\_12`.

- BUY RSI: **52–70**; SELL RSI: **30–48**.
- Minimum body: **0.4**; relative volume: **1.2**; trend separation/ATR: **0.25**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate after AI outage; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.658**, eksperimen [#1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_bfbec40fad69fe519cee.json).
- Kandidat PF tertinggi: **15 transaksi**, net **Rp-333.910**, max DD **10.32%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Selesaikan job berjalan, verifikasi hasil, lalu lanjut hanya jika masih ada slot.**

## Errors — kegagalan dan pemulihan

- [Run #51828052859](https://github.com/ayabenz/mt5/actions/runs/51828052859) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- [Run #51814726261](https://github.com/ayabenz/mt5/actions/runs/51814726261) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.

## Links

- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)
- [Audit antar-generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_campaigns/audits)
- [Semua hasil eksperimen dan generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research)
- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)
- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)

---

Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.
