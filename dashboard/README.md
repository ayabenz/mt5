# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Install fixed research dependencies**

- Run terakhir: [#51832262832](https://github.com/ayabenz/mt5/actions/runs/51832262832) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-25T18:53:09Z` (UTC).
- Generasi saat ini: **4**, progress **3 / 12**; selesai pada generasi sebelumnya: **36**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_840515774a34ca5c4cd5.json) | ai | trend\_retest | 0.154 | -644.631 | 10.74% | 9 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_6f1233cbc51d9b77dc56.json) | bounded\_fallback | trend\_retest | 0.000 | -608.819 | 10.15% | 6 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_b0698c48345a4b901f60.json) | bounded\_fallback | trend\_retest | 0.000 | -661.870 | 11.03% | 7 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_b0698c48345a4b901f60.json) — `trend\_retest`.

- BUY RSI: **56–72**; SELL RSI: **28–44**.
- Minimum body: **0.6**; relative volume: **0.0**; trend separation/ATR: **0.25**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate after AI outage; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.154**, eksperimen [#1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_840515774a34ca5c4cd5.json).
- Kandidat PF tertinggi: **9 transaksi**, net **Rp-644.631**, max DD **10.74%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Selesaikan job berjalan, verifikasi hasil, lalu lanjut hanya jika masih ada slot.**

## Errors — kegagalan dan pemulihan

- [Run #51831489050](https://github.com/ayabenz/mt5/actions/runs/51831489050) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- [Run #51828052859](https://github.com/ayabenz/mt5/actions/runs/51828052859) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.

## Links

- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)
- [Audit antar-generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_campaigns/audits)
- [Semua hasil eksperimen dan generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research)
- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)
- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)

---

Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.
