# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: train — Fetch ONLY 2023-Apr 2025 training market shards**

- Run terakhir: [#51828076208](https://github.com/ayabenz/mt5/actions/runs/51828076208) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-25T18:18:42Z` (UTC).
- Generasi saat ini: **2**, progress **12 / 12**; selesai pada generasi sebelumnya: **12**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_5927a107430b51af72d0.json) | ai | trend\_retest | 0.154 | -644.631 | 10.74% | 9 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_38adedc6cc5e19dfa08e.json) | bounded\_fallback | trend\_retest | 0.264 | -637.761 | 10.63% | 11 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_2033e4c6d02c3697bb1b.json) | bounded\_fallback | trend\_retest | 0.000 | -604.486 | 10.07% | 6 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_3098cb2238d2d5ad5f8a.json) | bounded\_fallback | trend\_retest | 0.000 | -624.560 | 10.41% | 7 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_a982ad77fad25ff64bbc.json) | bounded\_fallback | channel\_breakout\_6 | 0.688 | -362.397 | 10.22% | 18 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_b8434206fba25a338720.json) | bounded\_fallback | channel\_breakout\_6 | 0.138 | -505.121 | 10.29% | 7 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_833770d4689801c41c30.json) | bounded\_fallback | channel\_breakout\_6 | 0.151 | -666.997 | 11.15% | 9 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_4ac68f61bdd0a630e7de.json) | bounded\_fallback | trend\_retest | 0.000 | -674.102 | 11.24% | 7 | DD stop |
| [9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_62718c6cfd592540ae5b.json) | bounded\_fallback | channel\_breakout\_6 | 0.495 | -466.238 | 10.21% | 12 | DD stop |
| [10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_a8a90ae20cef369edd89.json) | bounded\_fallback | trend\_retest | 0.000 | -674.835 | 11.25% | 7 | DD stop |
| [11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_5da68d05141077f436c3.json) | bounded\_fallback | channel\_breakout\_6 | 0.263 | -457.316 | 10.07% | 7 | DD stop |
| [12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_dbe1f142da0469472d36.json) | bounded\_fallback | trend\_retest | 0.425 | -673.672 | 11.23% | 16 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_dbe1f142da0469472d36.json) — `trend\_retest`.

- BUY RSI: **54–68**; SELL RSI: **32–46**.
- Minimum body: **0.4**; relative volume: **1.0**; trend separation/ATR: **0.1**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate after AI outage; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.688**, eksperimen [#5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_a982ad77fad25ff64bbc.json).
- Kandidat PF tertinggi: **18 transaksi**, net **Rp-362.397**, max DD **10.22%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Audit expectancy dan robustness, lalu segera mulai generasi berikutnya jika hipotesis baru yang valid tersedia; tidak ada batas satu kampanye per hari.**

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
