# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose — Set up job**

- Run terakhir: [#51890038070](https://github.com/ayabenz/mt5/actions/runs/51890038070) — `in\_progress` / `belum selesai`.
- Waktu mulai run: `2026-12-26T03:24:24Z` (UTC).
- Generasi saat ini: **10**, progress **5 / 12**; selesai pada generasi sebelumnya: **108**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_6ad789e89a171ee56b9d.json) | bounded\_fallback | expression\_v1 | 1.031 | 42.921 | 10.03% | 22 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_d3ce6aa5d850bf0259b0.json) | bounded\_fallback | expression\_v1 | 0.295 | -632.068 | 10.53% | 11 | DD stop |
| [3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_a60acf1404403e86da71.json) | bounded\_fallback | expression\_v1 | 0.497 | -370.426 | 10.62% | 9 | DD stop |
| [4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_8e36f5efcdf97295afce.json) | bounded\_fallback | expression\_v1 | 0.611 | -636.214 | 10.74% | 27 | DD stop |
| [5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_f755278f6f9d54a07806.json) | bounded\_fallback | expression\_v1 | 0.705 | -273.709 | 10.89% | 14 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_f755278f6f9d54a07806.json) — `expression\_v1`.

- BUY RSI: **?–?**; SELL RSI: **?–?**.
- Minimum body: **?**; relative volume: **?**; trend separation/ATR: **?**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Reviewed structurally distinct expression candidate; diagnostic-driven exploration.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.174**; transaksi: **14**.
- Exit: stop **10**; take **4**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.730**, net **Rp-237.497**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **1309**; PF: **0.732**; average realized R: **-0.188**.
- Observed max drawdown: **23.00%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **1.031**, eksperimen [#1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_6ad789e89a171ee56b9d.json).
- Kandidat PF tertinggi: **22 transaksi**, net **Rp42.921**, max DD **10.03%**.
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
