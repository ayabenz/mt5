# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Propose one bounded strategy hypothesis**

- Run terakhir: [#51834307102](https://github.com/ayabenz/mt5/actions/runs/51834307102) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-25T19:10:07Z` (UTC).
- Generasi saat ini: **4**, progress **11 / 12**; selesai pada generasi sebelumnya: **36**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_840515774a34ca5c4cd5.json) | ai | trend\_retest | 0.154 | -644.631 | 10.74% | 9 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_6f1233cbc51d9b77dc56.json) | bounded\_fallback | trend\_retest | 0.000 | -608.819 | 10.15% | 6 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_b0698c48345a4b901f60.json) | bounded\_fallback | trend\_retest | 0.000 | -661.870 | 11.03% | 7 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_4207770f1200f7868183.json) | bounded\_fallback | trend\_impulse | 0.205 | -515.205 | 10.56% | 7 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_350f167de1c74cdddc86.json) | bounded\_fallback | trend\_retest | 0.112 | -620.971 | 10.35% | 8 | DD stop |
| [6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_67b71e000986b16650a3.json) | bounded\_fallback | channel\_breakout\_6 | 0.602 | -502.541 | 10.15% | 19 | DD stop |
| [7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_fb11e67b21b090515f48.json) | bounded\_fallback | channel\_breakout\_12 | 0.256 | -608.897 | 10.15% | 11 | DD stop |
| [8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_e625f9448707fb9aa945.json) | bounded\_fallback | channel\_breakout\_12 | 0.558 | -485.838 | 10.65% | 16 | DD stop |
| [9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_9d90e718ab5ea26d9fe4.json) | bounded\_fallback | liquidity\_sweep\_reversal | 0.193 | -631.268 | 10.52% | 9 | DD stop |
| [10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_ec09baf92704317643ee.json) | bounded\_fallback | trend\_impulse | 0.297 | -594.689 | 10.21% | 10 | DD stop |
| [11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_f1b3d703b00dbc732c25.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.953 | -64.936 | 10.51% | 22 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_f1b3d703b00dbc732c25.json) — `volatility\_squeeze\_breakout`.

- BUY RSI: **52–70**; SELL RSI: **30–48**.
- Minimum body: **0.0**; relative volume: **0.0**; trend separation/ATR: **0.1**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Deterministic bounded candidate after AI outage; training-only.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.035**; transaksi: **22**.
- Exit: stop **13**; take **9**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.670**, net **Rp-457.950**.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.953**, eksperimen [#11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_f1b3d703b00dbc732c25.json).
- Kandidat PF tertinggi: **22 transaksi**, net **Rp-64.936**, max DD **10.51%**.
- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.
- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.
- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.

## Next — pekerjaan berikutnya

**Selesaikan job berjalan, verifikasi hasil, lalu lanjut hanya jika masih ada slot.**

## Errors — kegagalan dan pemulihan

- [Run #51833362795](https://github.com/ayabenz/mt5/actions/runs/51833362795) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- [Run #51831489050](https://github.com/ayabenz/mt5/actions/runs/51831489050) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).
- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.

## Links

- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)
- [Audit antar-generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_campaigns/audits)
- [Semua hasil eksperimen dan generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research)
- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)
- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)

---

Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.
