# AI Agent Dashboard — XAUUSD

> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.

## Now — sedang dikerjakan

**Sedang berjalan: propose**

- Run terakhir: [#52159933419](https://github.com/ayabenz/mt5/actions/runs/52159933419) — `queued` / `belum selesai`.
- Waktu mulai run: `2026-12-27T19:29:44Z` (UTC).
- Generasi saat ini: **42**, progress **2 / 12**; selesai pada generasi sebelumnya: **492**.
- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.

## Done — yang sudah selesai

| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |
|---:|---|---|---:|---:|---:|---:|---|
| [1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_042/experiment_d9f9f1153276d20812f0.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.587 | -265.467 | 10.08% | 9 | DD stop |
| [2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_042/experiment_61ddcd24e4e38b2e1d94.json) | bounded\_fallback | volatility\_squeeze\_breakout | 0.829 | -167.667 | 10.16% | 15 | DD stop |

## Strategy — strategi yang dipakai

**Strategi terakhir yang dipublikasikan:** [eksperimen #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_042/experiment_61ddcd24e4e38b2e1d94.json) — `volatility\_squeeze\_breakout`.

- BUY RSI: **56–72**; SELL RSI: **28–44**.
- Minimum body: **0.0**; relative volume: **1.0**; trend separation/ATR: **0.1**.
- Asal proposal: `bounded\_fallback`.
- Hipotesis: Reviewed bounded legacy fallback; not a proven profitable signal.

Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.

## Failure diagnosis — bukti transaksi (training)

- Observasi utama: `total\_drawdown\_halt`.
- Realized average R: **-0.057**; transaksi: **15**.
- Exit: stop **9**; take **6**.
- Exit pada entry bar: **0**; gap stop: **0**.
- Hipotesis (bukan sebab kausal terbukti): insufficient\_trades\_for\_independent\_inference, stop\_exits\_exceed\_targets, max\_drawdown\_protection\_triggered.
- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **0.657**, net **Rp-347.243**.

### Full-period shadow diagnostics — NOT for EA promotion

- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.
- Full-training trades: **343**; PF: **0.518**; average realized R: **-0.350**.
- Observed max drawdown: **11.79%**; final open position: **False**.
- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.

## Performance — kualitas riset

- PF tertinggi **pada training**: **0.829**, eksperimen [#2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_042/experiment_61ddcd24e4e38b2e1d94.json).
- Kandidat PF tertinggi: **15 transaksi**, net **Rp-167.667**, max DD **10.16%**.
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

## Riwayat seluruh generasi Strategy Lab

**494 eksperimen terpublikasi, 42 generasi.**

Normal: risk 2%, daily DD 5%, total DD 10%. Shadow: risk sintetis 0.1%, tanpa penghentian DD; bukan eksekusi broker. n/a = tidak tercatat. Semua hasil training, bukan validasi independen. Ranking tidak meloloskan EA.

### Ringkasan per generasi

| Generasi | Selesai | PF normal terbaik | Kandidat | PF shadow terbaik | Kandidat | DD stop |
|---:|---:|---:|---|---:|---|---:|
| 1 | 12/12 | 0.737 | [G1 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_a6aa9d0fa70b61fe8d2f.json) | n/a | n/a | 12 |
| 2 | 12/12 | 0.688 | [G2 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_a982ad77fad25ff64bbc.json) | n/a | n/a | 12 |
| 3 | 12/12 | 0.715 | [G3 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_5b721e2fc3c7284f0526.json) | n/a | n/a | 12 |
| 4 | 12/12 | 0.953 | [G4 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_f1b3d703b00dbc732c25.json) | n/a | n/a | 12 |
| 5 | 12/12 | 0.947 | [G5 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_e668678e70692e5e23d1.json) | 0.458 | [G5 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_65b4ca2a5cc51b6ef887.json) | 12 |
| 6 | 12/12 | 0.763 | [G6 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_e738aed34c85d467fcf1.json) | 0.707 | [G6 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_2807bdae6b90aca72b56.json) | 12 |
| 7 | 12/12 | 0.759 | [G7 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_df153b7242696f57d891.json) | 0.656 | [G7 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_6552308a66cb528b4c23.json) | 12 |
| 8 | 12/12 | 0.388 | [G8 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_fa454263e44cf7951f41.json) | 0.681 | [G8 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_51b48f6e607cb6a9e7df.json) | 12 |
| 9 | 12/12 | 0.508 | [G9 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_de0346299a072c7aac58.json) | 0.692 | [G9 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_18a2548f055ff8bb6e98.json) | 12 |
| 10 | 12/12 | 1.031 | [G10 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_6ad789e89a171ee56b9d.json) | 0.763 | [G10 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_d3ce6aa5d850bf0259b0.json) | 12 |
| 11 | 12/12 | 1.428 | [G11 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_48600eb68ea8a6c6cc02.json) | 0.950 | [G11 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_48600eb68ea8a6c6cc02.json) | 12 |
| 12 | 12/12 | 0.920 | [G12 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_f59a7636dfead2c27fbf.json) | 0.712 | [G12 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_f59a7636dfead2c27fbf.json) | 12 |
| 13 | 12/12 | 1.171 | [G13 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_6b1df5c706191cdede6e.json) | 0.692 | [G13 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_6b1df5c706191cdede6e.json) | 12 |
| 14 | 12/12 | 0.815 | [G14 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_a31a324dfa5a20aee722.json) | 0.685 | [G14 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_a31a324dfa5a20aee722.json) | 12 |
| 15 | 12/12 | 0.817 | [G15 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_06266c553eb4c92b0d33.json) | 0.685 | [G15 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_38c66f1f239f4a8f61a4.json) | 12 |
| 16 | 12/12 | 0.817 | [G16 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_ffd5f9988de67ff1d4e1.json) | 0.711 | [G16 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_6d9127a6cfe6702eef46.json) | 12 |
| 17 | 12/12 | 0.817 | [G17 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_8a54ea1856692cca90df.json) | 0.711 | [G17 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_7ec2cb096e98f630c9ad.json) | 12 |
| 18 | 12/12 | 0.875 | [G18 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_e36dfbef007578efd782.json) | 0.711 | [G18 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_128328ad47a385ddc0fe.json) | 12 |
| 19 | 12/12 | 0.755 | [G19 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_146b84e3d6499e7c020d.json) | 0.711 | [G19 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_146b84e3d6499e7c020d.json) | 12 |
| 20 | 12/12 | 0.704 | [G20 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_616faa18d561036d489d.json) | 0.669 | [G20 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_616faa18d561036d489d.json) | 12 |
| 21 | 12/12 | 1.286 | [G21 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_0d26766dba09fe91a97e.json) | 0.711 | [G21 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_dfc8ac18c63502976908.json) | 12 |
| 22 | 12/12 | 1.246 | [G22 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_f91ab1617c34ee0064e9.json) | 0.711 | [G22 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_01b397c906e12310ef85.json) | 12 |
| 23 | 12/12 | 0.930 | [G23 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_7c76dd37b02d8957ca94.json) | 0.722 | [G23 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_7c76dd37b02d8957ca94.json) | 12 |
| 24 | 12/12 | 0.930 | [G24 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_fb80e67a8903729ee2f7.json) | 0.722 | [G24 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_fb80e67a8903729ee2f7.json) | 12 |
| 25 | 12/12 | 0.744 | [G25 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_a9b867203f277cecf968.json) | 0.660 | [G25 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_5bb2693c077fc80abcfc.json) | 12 |
| 26 | 12/12 | 1.286 | [G26 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_158c422e1c225684310d.json) | 0.709 | [G26 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_7757703ada68f8046e72.json) | 12 |
| 27 | 12/12 | 0.755 | [G27 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_19effeaf6e5cfdade263.json) | 0.711 | [G27 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_19effeaf6e5cfdade263.json) | 12 |
| 28 | 12/12 | 1.276 | [G28 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_265aec0439b0dd2cd5d9.json) | 0.820 | [G28 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_265aec0439b0dd2cd5d9.json) | 12 |
| 29 | 12/12 | 1.276 | [G29 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_48db47e43671a2d30057.json) | 0.820 | [G29 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_48db47e43671a2d30057.json) | 12 |
| 30 | 12/12 | 1.015 | [G30 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_e09e6339153dc6879be8.json) | 0.736 | [G30 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_e09e6339153dc6879be8.json) | 12 |
| 31 | 12/12 | 1.015 | [G31 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_8b69b89e7a42b7fc8a8d.json) | 0.736 | [G31 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_8b69b89e7a42b7fc8a8d.json) | 12 |
| 32 | 12/12 | 0.828 | [G32 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_00e44b0c153c9ed5c455.json) | 0.711 | [G32 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_5ad9302c8a98e6f11a96.json) | 12 |
| 33 | 12/12 | 1.286 | [G33 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_3c5908d179016c4c8e72.json) | 0.711 | [G33 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_c15fd323b23ab8915d5a.json) | 12 |
| 34 | 12/12 | 0.854 | [G34 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_58c19d850913ef95f4a3.json) | 0.711 | [G34 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_68f7da43b0332bd2a7f8.json) | 12 |
| 35 | 12/12 | 0.872 | [G35 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_fee5889448155595d415.json) | 0.711 | [G35 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_639e1f11f23af248786e.json) | 12 |
| 36 | 12/12 | 0.889 | [G36 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_a8bc4560f6c6898a0ea5.json) | 0.711 | [G36 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_1774623890c5f8d43511.json) | 12 |
| 37 | 12/12 | 0.854 | [G37 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_7c915b3741b49606f624.json) | 0.711 | [G37 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_e9e3070dc16e31b28ca7.json) | 11 |
| 38 | 12/12 | 0.955 | [G38 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_68296e832a8f5cda3119.json) | 0.711 | [G38 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_2ed0acaee7aade3ddbff.json) | 12 |
| 39 | 12/12 | 1.082 | [G39 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_9ecd04dadfcb1354f2f3.json) | 0.711 | [G39 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_336bb61c7f8bdf7dc6e5.json) | 11 |
| 40 | 12/12 | 1.419 | [G40 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_839f7af90663ac0d9ac5.json) | 0.695 | [G40 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_99f1e3d411e58b6d5d63.json) | 10 |
| 41 | 12/12 | 0.974 | [G41 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_9c9a16574f0fd60a8013.json) | 0.695 | [G41 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_6f50e196956f9ed7d3d7.json) | 12 |
| 42 | 2/12 | 0.829 | [G42 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_042/experiment_61ddcd24e4e38b2e1d94.json) | 0.518 | [G42 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_042/experiment_61ddcd24e4e38b2e1d94.json) | 2 |

### Top 10 PF normal (bukan bukti robustness)

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G11 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_48600eb68ea8a6c6cc02.json) | expression\_v1 — donchian\_high, donchian\_low, ema, ema, volume\_ratio | ai | 1.428 | 375.955 | 10.79% | 14 | DD stop | 0.950 | 28 | 1.42% | 1.412 | 1.564 | 0.666 | 0.000 |
| [G40 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_839f7af90663ac0d9ac5.json) | volatility\_squeeze\_breakout | bounded\_fallback | 1.419 | 418.002 | 10.24% | 18 | DD stop | 0.452 | 426 | 17.02% | 0.999 | 1.419 | 0.221 | 0.128 |
| [G21 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_0d26766dba09fe91a97e.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 1.286 | 326.739 | 10.35% | 18 | DD stop | 0.706 | 3874 | 56.06% | 1.152 | 1.286 | 0.531 | 0.465 |
| [G26 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_158c422e1c225684310d.json) | expression\_v1 — ema, sma | ai | 1.286 | 326.739 | 10.35% | 18 | DD stop | 0.706 | 3874 | 56.06% | 1.152 | 1.286 | 0.531 | 0.465 |
| [G33 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_3c5908d179016c4c8e72.json) | expression\_v1 — ema, sma, volume\_ratio, roc, atr | ai | 1.286 | 326.739 | 10.35% | 18 | DD stop | 0.706 | 3874 | 56.06% | 1.152 | 1.286 | 0.531 | 0.465 |
| [G33 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_19dc7c521bbfc3a346fa.json) | expression\_v1 — ema, sma, volume\_ratio, roc | ai | 1.286 | 326.739 | 10.35% | 18 | DD stop | 0.706 | 3874 | 56.06% | 1.152 | 1.286 | 0.531 | 0.465 |
| [G28 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_265aec0439b0dd2cd5d9.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G29 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_48db47e43671a2d30057.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G29 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_baedc65f32769938b263.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G22 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_f91ab1617c34ee0064e9.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 1.246 | 386.041 | 10.89% | 24 | DD stop | 0.674 | 4141 | 62.98% | 1.071 | 1.246 | 1.051 | 0.556 |

### Top 10 PF shadow (minimal 300 transaksi diagnostik)

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G28 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_265aec0439b0dd2cd5d9.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G29 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_48db47e43671a2d30057.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G29 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_baedc65f32769938b263.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G29 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_d1317e264ab9b286ec72.json) | expression\_v1 — ema, sma, volume\_sma | ai | 0.614 | -442.632 | 10.04% | 16 | DD stop | 0.769 | 467 | 8.37% | 0.614 | 0.614 | 0.000 | 0.891 |
| [G10 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_d3ce6aa5d850bf0259b0.json) | expression\_v1 — donchian\_high, donchian\_low, ema | bounded\_fallback | 0.295 | -632.068 | 10.53% | 11 | DD stop | 0.763 | 1843 | 28.11% | 0.000 | 0.295 | 0.471 | 0.219 |
| [G30 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_e09e6339153dc6879be8.json) | expression\_v1 — ema, sma, volume\_sma, volume\_ratio | ai | 1.015 | 15.152 | 10.71% | 15 | DD stop | 0.736 | 3943 | 54.80% | 0.902 | 1.015 | 0.344 | 0.875 |
| [G31 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_8b69b89e7a42b7fc8a8d.json) | expression\_v1 — ema, sma, volume\_sma, volume\_ratio | ai | 1.015 | 15.152 | 10.71% | 15 | DD stop | 0.736 | 3943 | 54.80% | 0.902 | 1.015 | 0.344 | 0.875 |
| [G10 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_f755278f6f9d54a07806.json) | expression\_v1 — volume\_ratio, rsi, ema | bounded\_fallback | 0.705 | -273.709 | 10.89% | 14 | DD stop | 0.732 | 1309 | 23.00% | 0.730 | 0.705 | 0.632 | 0.760 |
| [G23 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_7c76dd37b02d8957ca94.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 0.930 | -97.243 | 10.91% | 21 | DD stop | 0.722 | 2221 | 35.64% | 0.850 | 0.930 | 0.000 | 0.549 |
| [G23 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_ca97d87b9970d7742bb8.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 0.930 | -97.243 | 10.91% | 21 | DD stop | 0.722 | 2221 | 35.64% | 0.850 | 0.930 | 0.000 | 0.549 |

### Semua eksperimen (urut generasi dan nomor)

#### Generasi 42 — 2/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G42 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_042/experiment_d9f9f1153276d20812f0.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.587 | -265.467 | 10.08% | 9 | DD stop | 0.488 | 227 | 8.63% | 0.313 | 0.587 | 0.451 | 0.493 |
| [G42 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_042/experiment_61ddcd24e4e38b2e1d94.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.829 | -167.667 | 10.16% | 15 | DD stop | 0.518 | 343 | 11.79% | 0.657 | 0.829 | 0.446 | 0.000 |

#### Generasi 41 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G41 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_3ab7c2609e8f8fb1654e.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.593 | -294.638 | 11.38% | 10 | DD stop | 0.470 | 174 | 6.77% | 0.476 | 0.593 | 0.336 | 0.115 |
| [G41 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_65ba4d66f3331ac217be.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.557 | -621.038 | 10.35% | 21 | DD stop | 0.646 | 28 | 0.74% | 0.365 | 0.365 | 1.122 | 0.000 |
| [G41 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_9720df61bfa166e36ec9.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.770 | -290.595 | 10.21% | 19 | DD stop | 0.496 | 520 | 17.98% | 0.626 | 0.770 | 0.222 | 0.693 |
| [G41 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_24f6800c94cb4fa6f621.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.417 | -383.897 | 10.50% | 8 | DD stop | 0.483 | 200 | 7.57% | 0.357 | 0.417 | 0.957 | 0.486 |
| [G41 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_6f50e196956f9ed7d3d7.json) | expression\_v1 — ema, sma, volume\_ratio | ai | 0.656 | -320.795 | 11.26% | 13 | DD stop | 0.695 | 4618 | 63.62% | 1.016 | 0.656 | 0.591 | 0.833 |
| [G41 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_71d3d9da0e97aabb598f.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.000 | -646.133 | 10.77% | 8 | DD stop | 0.494 | 33 | 1.45% | 0.000 | 0.000 | 0.485 | 0.532 |
| [G41 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_08b2fb51e52cddcc828e.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.454 | -604.880 | 10.08% | 16 | DD stop | 0.389 | 18 | 0.85% | 0.403 | 0.244 | 0.677 | 0.000 |
| [G41 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_0f29630a3dbded26c9cb.json) | expression\_v1 — ema, zscore, volume\_ratio | ai | 0.656 | -320.795 | 11.26% | 13 | DD stop | 0.695 | 4618 | 63.62% | 1.016 | 0.656 | 0.591 | 0.833 |
| [G41 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_a4edd552a493ef689310.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.388 | -519.749 | 11.08% | 11 | DD stop | 0.394 | 53 | 2.75% | 0.249 | 0.388 | 0.403 | 0.248 |
| [G41 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_dcff7c39da30c349d395.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.911 | -110.563 | 10.25% | 20 | DD stop | 0.471 | 437 | 16.20% | 0.721 | 0.911 | 0.467 | 0.808 |
| [G41 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_9c9a16574f0fd60a8013.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.974 | -34.410 | 10.89% | 22 | DD stop | 0.441 | 508 | 20.10% | 0.662 | 0.974 | 0.217 | 0.625 |
| [G41 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_041/experiment_ea8167b0ff65891f7565.json) | expression\_v1 — ema, sma, zscore, volume\_ratio, fvg\_bull\_retest, structure\_break\_up | ai | 0.656 | -320.795 | 11.26% | 13 | DD stop | 0.695 | 4618 | 63.62% | 1.016 | 0.656 | 0.591 | 0.833 |

#### Generasi 40 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G40 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_43713c7e81255a8ef0d6.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.371 | -510.951 | 10.93% | 10 | DD stop | 0.373 | 28 | 1.51% | 0.256 | 0.371 | 0.498 | 0.000 |
| [G40 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_839f7af90663ac0d9ac5.json) | volatility\_squeeze\_breakout | bounded\_fallback | 1.419 | 418.002 | 10.24% | 18 | DD stop | 0.452 | 426 | 17.02% | 0.999 | 1.419 | 0.221 | 0.128 |
| [G40 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_9915d201f90f4ba9f5e0.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.490 | -637.931 | 10.63% | 18 | DD stop | 0.436 | 24 | 1.24% | 0.453 | 0.637 | 0.214 | 1.030 |
| [G40 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_c826d13b01f2ccb4b9b3.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.795 | -138.053 | 10.30% | 10 | DD stop | 0.490 | 219 | 8.46% | 0.423 | 0.795 | 0.158 | 0.435 |
| [G40 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_641ac519d29dc5236570.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.293 | -664.082 | 11.07% | 13 | DD stop | 0.232 | 14 | 0.92% | 0.301 | 0.295 | 0.292 | 0.000 |
| [G40 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_f5a232a308e5d44a3491.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.284 | -382.403 | 6.37% | 7 | Training only | 0.233 | 7 | 0.46% | 0.274 | 0.000 | 0.426 | n/a |
| [G40 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_a9e07e79ec369dcb55bf.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.208 | -575.386 | 9.59% | 9 | Training only | 0.175 | 9 | 0.66% | 0.199 | 0.000 | 0.336 | 0.000 |
| [G40 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_3c602f581c05103b98e7.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.398 | -498.746 | 10.74% | 11 | DD stop | 0.439 | 57 | 2.67% | 0.264 | 0.398 | 0.408 | 0.248 |
| [G40 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_397d81bfe87a3a50b8bf.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.118 | -624.031 | 10.40% | 8 | DD stop | 0.353 | 43 | 2.38% | 0.113 | 0.118 | 0.220 | 0.321 |
| [G40 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_c3b14a8ace8ec81091b7.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.118 | -624.031 | 10.40% | 8 | DD stop | 0.420 | 46 | 2.20% | 0.113 | 0.118 | 0.229 | 0.321 |
| [G40 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_322eb89373cbf1f7cece.json) | expression\_v1 — bollinger\_lower, bollinger\_upper, volume\_ratio, rsi | ai | 0.276 | -399.405 | 10.02% | 7 | DD stop | 0.687 | 3743 | 56.24% | 0.410 | 0.276 | 0.755 | 0.697 |
| [G40 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_040/experiment_99f1e3d411e58b6d5d63.json) | expression\_v1 — ema, sma, zscore, volume\_ratio | ai | 0.656 | -320.795 | 11.26% | 13 | DD stop | 0.695 | 4618 | 63.62% | 1.016 | 0.656 | 0.591 | 0.833 |

#### Generasi 39 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G39 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_9ecd04dadfcb1354f2f3.json) | volatility\_squeeze\_breakout | bounded\_fallback | 1.082 | 95.677 | 10.05% | 19 | DD stop | 0.477 | 474 | 17.56% | 0.911 | 1.082 | 0.201 | 0.122 |
| [G39 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_22618ea87cb9eb2e7d55.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.523 | -473.952 | 9.25% | 15 | Training only | 0.513 | 15 | 0.56% | 0.360 | 0.000 | 1.308 | 0.000 |
| [G39 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_5f68a5277839171ac474.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.704 | -276.116 | 11.30% | 14 | DD stop | 0.481 | 256 | 9.86% | 0.599 | 0.704 | 0.326 | 0.480 |
| [G39 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_c6bfcaf57c89eabe0e4f.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.490 | -637.931 | 10.63% | 18 | DD stop | 0.436 | 24 | 1.24% | 0.453 | 0.637 | 0.214 | 1.030 |
| [G39 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_cbd07ac472a7454afaea.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.398 | -438.583 | 10.90% | 9 | DD stop | 0.342 | 25 | 1.31% | 0.252 | 0.191 | 0.241 | 0.000 |
| [G39 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_8aa3a27962ec9bd4ae4f.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.680 | -272.437 | 11.47% | 12 | DD stop | 0.522 | 251 | 8.73% | 0.586 | 0.680 | 0.421 | 0.000 |
| [G39 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_336bb61c7f8bdf7dc6e5.json) | expression\_v1 — ema, sma, zscore, volume\_ratio | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G39 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_e2ae66d6155386ff1a4a.json) | expression\_v1 — ema, sma | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G39 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_dc2c98c7fbb8c6021707.json) | expression\_v1 — ema, volume\_ratio, zscore, structure\_break\_up | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G39 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_2990f594a199e50ba8dc.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.739 | -344.452 | 11.06% | 20 | DD stop | 0.494 | 488 | 17.07% | 0.642 | 0.739 | 0.222 | 0.650 |
| [G39 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_91eddd7eb1cb44cf9c86.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.236 | -526.621 | 11.19% | 8 | DD stop | 0.574 | 44 | 1.45% | 0.161 | 0.236 | 0.788 | 0.000 |
| [G39 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_039/experiment_0416d1a5da8d72d933ff.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.326 | -600.205 | 10.00% | 11 | DD stop | 0.395 | 31 | 1.44% | 0.229 | 0.326 | 0.606 | 0.000 |

#### Generasi 38 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G38 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_ee63805c76ed7a03bbc2.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.293 | -664.082 | 11.07% | 13 | DD stop | 0.232 | 14 | 0.92% | 0.301 | 0.295 | 0.292 | 0.000 |
| [G38 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_2ed0acaee7aade3ddbff.json) | expression\_v1 — ema, sma, donchian\_low, structure\_break\_up, volume\_ratio, atr | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G38 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_13e6a5b09e9e3a7931c9.json) | expression\_v1 — ema, sma, volume\_ratio, atr, donchian\_low, donchian\_high, structure\_break\_up | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G38 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_68296e832a8f5cda3119.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.955 | -60.790 | 11.29% | 22 | DD stop | 0.449 | 507 | 19.79% | 0.677 | 0.955 | 0.232 | 0.629 |
| [G38 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_d5e0bfb3c9d7579d2e92.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.185 | -517.748 | 10.38% | 7 | DD stop | 0.447 | 168 | 6.87% | 0.166 | 0.185 | 0.698 | 0.597 |
| [G38 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_7ff05879742f098e415a.json) | expression\_v1 — ema, donchian\_low, donchian\_high, volume\_ratio, atr | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G38 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_a81afb0ed353ad2dcad7.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.307 | -655.302 | 10.92% | 12 | DD stop | 0.221 | 14 | 0.93% | 0.273 | 0.276 | 0.282 | 0.000 |
| [G38 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_76e4eb5847e3cfe3cd28.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.485 | -516.795 | 11.27% | 13 | DD stop | 0.519 | 92 | 3.49% | 0.373 | 0.485 | 0.485 | 0.195 |
| [G38 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_5356742b347c57d514da.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.413 | -390.341 | 10.60% | 8 | DD stop | 0.456 | 189 | 7.65% | 0.318 | 0.413 | 0.850 | 0.526 |
| [G38 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_397e04a1401bed91af93.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.243 | -506.862 | 10.87% | 8 | DD stop | 0.529 | 32 | 1.21% | 0.148 | 0.243 | 0.904 | 0.000 |
| [G38 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_5bf202f54c467e63b4f4.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.418 | -605.234 | 10.09% | 14 | DD stop | 0.477 | 156 | 5.86% | 0.357 | 0.418 | 0.786 | 0.252 |
| [G38 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_038/experiment_6bc4b51745dac05cfd19.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.757 | -210.768 | 10.29% | 13 | DD stop | 0.510 | 299 | 10.57% | 0.606 | 0.757 | 0.524 | 0.496 |

#### Generasi 37 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G37 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_9aff62a220c7f3718392.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.788 | -143.982 | 10.39% | 10 | DD stop | 0.523 | 255 | 8.96% | 0.406 | 0.788 | 0.354 | 0.000 |
| [G37 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_7c915b3741b49606f624.json) | expression\_v1 — ema, sma, volume\_ratio, atr, donchian\_low, donchian\_high | ai | 0.854 | -409.451 | 11.06% | 41 | DD stop | 0.652 | 3922 | 64.78% | 0.910 | 0.854 | 1.142 | 0.527 |
| [G37 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_9b06d5a79cd68187b5d4.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.284 | -382.403 | 6.37% | 7 | Training only | 0.233 | 7 | 0.46% | 0.274 | 0.000 | 0.426 | n/a |
| [G37 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_e9e3070dc16e31b28ca7.json) | expression\_v1 — ema, donchian\_high, donchian\_low, volume\_ratio, atr | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G37 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_e707fc0d5df8aba23420.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.587 | -265.467 | 10.08% | 9 | DD stop | 0.467 | 196 | 7.94% | 0.313 | 0.587 | 0.177 | 0.410 |
| [G37 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_470ee95e54278cc5b7ad.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.293 | -664.082 | 11.07% | 13 | DD stop | 0.232 | 14 | 0.92% | 0.301 | 0.295 | 0.292 | 0.000 |
| [G37 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_20ea37406d6a55016e70.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.193 | -633.635 | 10.56% | 9 | DD stop | 0.215 | 15 | 1.02% | 0.105 | 0.000 | 0.544 | 0.000 |
| [G37 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_0ac22088c4613910da18.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.398 | -438.583 | 10.90% | 9 | DD stop | 0.213 | 22 | 1.48% | 0.252 | 0.191 | 0.234 | 0.000 |
| [G37 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_b1e75eb4457c6cf13692.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.319 | -618.656 | 10.31% | 12 | DD stop | 0.406 | 13 | 0.77% | 0.273 | 0.358 | 0.461 | n/a |
| [G37 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_55357dafb27c987fe4d9.json) | expression\_v1 — ema, sma, volume\_ratio, atr, donchian\_low, donchian\_high | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G37 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_cf6fd0fc8da3c8bce62a.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.352 | -681.991 | 11.37% | 14 | DD stop | 0.332 | 21 | 1.13% | 0.302 | 0.000 | 0.688 | 0.000 |
| [G37 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_037/experiment_1047a1524adff64bed53.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.750 | -272.327 | 11.24% | 16 | DD stop | 0.515 | 330 | 11.45% | 0.650 | 0.750 | 0.446 | 0.000 |

#### Generasi 36 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G36 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_ffb7c2b4d09af3bd3962.json) | channel\_breakout\_12 | bounded\_fallback | 0.146 | -691.507 | 11.56% | 9 | DD stop | 0.634 | 805 | 18.28% | 0.161 | 0.146 | 0.665 | 0.142 |
| [G36 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_1774623890c5f8d43511.json) | expression\_v1 — ema, sma, volume\_ratio, atr, donchian\_high, donchian\_low | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G36 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_577d826de72e14fcad99.json) | channel\_breakout\_12 | bounded\_fallback | 0.378 | -427.062 | 11.22% | 9 | DD stop | 0.656 | 717 | 15.39% | 0.158 | 0.378 | 0.724 | 0.000 |
| [G36 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_9bc9cf8e677d9bf2ddd2.json) | trend\_retest | bounded\_fallback | 0.000 | -600.677 | 10.01% | 6 | DD stop | 0.529 | 474 | 14.75% | 0.000 | 0.000 | 0.392 | 0.647 |
| [G36 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_31fd491a90241f1fdd7a.json) | channel\_breakout\_6 | bounded\_fallback | 0.138 | -503.908 | 10.27% | 7 | DD stop | 0.579 | 683 | 18.14% | 0.314 | 0.138 | 0.349 | 0.254 |
| [G36 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_448e5c858efad9c3dd8d.json) | expression\_v1 — ema, donchian\_high, volume\_ratio, atr, sma | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G36 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_8344eef96f2dd062c77d.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.762 | -205.993 | 10.22% | 13 | DD stop | 0.485 | 281 | 10.62% | 0.604 | 0.762 | 0.329 | 0.428 |
| [G36 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_f2741e2c1e9b4e8d41eb.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.548 | -643.818 | 10.73% | 21 | DD stop | 0.558 | 24 | 0.75% | 0.365 | 0.365 | 1.052 | 0.000 |
| [G36 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_8b9b908f0f0a0f990d34.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.490 | -639.010 | 10.65% | 18 | DD stop | 0.485 | 26 | 1.20% | 0.482 | 0.637 | 0.220 | 1.030 |
| [G36 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_ef9ad65d2dfdb44390d4.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.307 | -655.302 | 10.92% | 12 | DD stop | 0.221 | 14 | 0.93% | 0.273 | 0.276 | 0.282 | 0.000 |
| [G36 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_c70d11f65fd3f0e5a9ea.json) | expression\_v1 — ema, sma, volume\_ratio, atr, donchian\_high, donchian\_low | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G36 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_036/experiment_a8bc4560f6c6898a0ea5.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.889 | -154.984 | 11.45% | 21 | DD stop | 0.489 | 415 | 15.06% | 0.821 | 0.889 | 0.210 | 0.352 |

#### Generasi 35 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G35 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_cc48722c2fcf68301b2a.json) | trend\_impulse | bounded\_fallback | 0.309 | -594.882 | 10.18% | 10 | DD stop | 0.643 | 1055 | 22.75% | 0.168 | 0.309 | 0.528 | 0.352 |
| [G35 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_300af49e322c9da76c52.json) | trend\_retest | bounded\_fallback | 0.366 | -657.514 | 10.96% | 14 | DD stop | 0.493 | 365 | 12.69% | 0.325 | 0.366 | 0.288 | 0.502 |
| [G35 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_86ff64f18608bbfb701c.json) | trend\_retest | bounded\_fallback | 0.000 | -673.856 | 11.23% | 7 | DD stop | 0.571 | 590 | 16.17% | 0.000 | 0.000 | 0.254 | 0.615 |
| [G35 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_639e1f11f23af248786e.json) | expression\_v1 — ema, sma, volume\_ratio, atr | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G35 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_4f0decafc0a25eb10088.json) | channel\_breakout\_12 | bounded\_fallback | 0.139 | -672.754 | 11.21% | 9 | DD stop | 0.612 | 1232 | 28.01% | 0.132 | 0.139 | 0.374 | 0.244 |
| [G35 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_fee5889448155595d415.json) | expression\_v1 — ema, sma, volume\_ratio, atr, roc | ai | 0.872 | -351.879 | 10.15% | 41 | DD stop | 0.660 | 3957 | 63.78% | 0.885 | 0.872 | 1.142 | 0.615 |
| [G35 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_f9b57a3ff4096043e850.json) | trend\_impulse | bounded\_fallback | 0.438 | -486.734 | 10.10% | 12 | DD stop | 0.600 | 369 | 10.04% | 0.418 | 0.438 | 0.410 | 0.674 |
| [G35 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_f229119e1bce028b6e8b.json) | channel\_breakout\_12 | bounded\_fallback | 0.754 | -407.826 | 10.40% | 27 | DD stop | 0.612 | 1036 | 24.06% | 0.732 | 0.754 | 0.316 | 0.141 |
| [G35 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_31fea0509c2c27dd5ade.json) | channel\_breakout\_6 | bounded\_fallback | 0.138 | -505.121 | 10.29% | 7 | DD stop | 0.684 | 791 | 15.02% | 0.450 | 0.138 | 0.528 | 0.258 |
| [G35 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_f97f497990227fef4c21.json) | expression\_v1 — ema, sma, volume\_ratio, atr | ai | 0.872 | -351.879 | 10.15% | 41 | DD stop | 0.660 | 3957 | 63.78% | 0.885 | 0.872 | 1.142 | 0.615 |
| [G35 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_ddac39715c1a0ef22a51.json) | channel\_breakout\_12 | bounded\_fallback | 0.537 | -610.166 | 10.17% | 21 | DD stop | 0.570 | 504 | 14.22% | 0.489 | 0.537 | 0.611 | 0.707 |
| [G35 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_035/experiment_0f0881e80b89be1808e4.json) | channel\_breakout\_6 | bounded\_fallback | 0.159 | -624.427 | 10.44% | 8 | DD stop | 0.654 | 1050 | 21.39% | 0.154 | 0.159 | 0.406 | 0.243 |

#### Generasi 34 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G34 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_f2d7346d9f39c92e93c4.json) | trend\_retest | bounded\_fallback | 0.366 | -657.514 | 10.96% | 14 | DD stop | 0.512 | 384 | 12.71% | 0.325 | 0.366 | 0.434 | 0.502 |
| [G34 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_9415e5cab0c2c3bd3b6f.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -617.717 | 10.30% | 6 | DD stop | 0.625 | 506 | 12.23% | 0.000 | 0.000 | 0.756 | 0.134 |
| [G34 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_fb4aa64a2f479d6217ae.json) | trend\_impulse | bounded\_fallback | 0.324 | -553.911 | 11.19% | 10 | DD stop | 0.615 | 948 | 22.22% | 0.200 | 0.324 | 0.729 | 0.252 |
| [G34 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_68f7da43b0332bd2a7f8.json) | expression\_v1 — ema, sma, volume\_ratio, roc, atr | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G34 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_162bcb2cf938c12b988c.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -601.038 | 10.02% | 6 | DD stop | 0.671 | 452 | 9.61% | 0.149 | 0.000 | 0.728 | 0.273 |
| [G34 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_58c19d850913ef95f4a3.json) | expression\_v1 — ema, sma, volume\_ratio, atr | ai | 0.854 | -409.451 | 11.06% | 41 | DD stop | 0.652 | 3922 | 64.78% | 0.910 | 0.854 | 1.142 | 0.527 |
| [G34 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_2928074421e6b1d26df8.json) | channel\_breakout\_12 | bounded\_fallback | 0.147 | -688.716 | 11.52% | 9 | DD stop | 0.647 | 938 | 19.92% | 0.156 | 0.147 | 0.614 | 0.133 |
| [G34 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_d07cccfd8b3a525ca55e.json) | channel\_breakout\_12 | bounded\_fallback | 0.112 | -679.397 | 11.32% | 9 | DD stop | 0.613 | 316 | 8.26% | 0.114 | 0.112 | 0.750 | 0.615 |
| [G34 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_17ab4da5745d15b2c866.json) | channel\_breakout\_6 | bounded\_fallback | 0.148 | -680.022 | 11.37% | 9 | DD stop | 0.648 | 853 | 18.30% | 0.158 | 0.148 | 0.245 | 0.000 |
| [G34 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_a688767abd793defc8ef.json) | trend\_impulse | bounded\_fallback | 0.297 | -594.689 | 10.21% | 10 | DD stop | 0.645 | 1147 | 24.02% | 0.293 | 0.297 | 0.651 | 0.251 |
| [G34 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_39bad405c67e91cef590.json) | channel\_breakout\_12 | bounded\_fallback | 0.147 | -688.716 | 11.52% | 9 | DD stop | 0.633 | 839 | 18.81% | 0.156 | 0.147 | 0.614 | 0.139 |
| [G34 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_034/experiment_2b2f716f5f48cfc0a89e.json) | channel\_breakout\_6 | bounded\_fallback | 0.264 | -454.525 | 10.02% | 7 | DD stop | 0.668 | 1099 | 21.49% | 0.170 | 0.264 | 0.483 | 0.402 |

#### Generasi 33 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G33 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_50b644c83db85600eafb.json) | trend\_retest | bounded\_fallback | 0.000 | -608.819 | 10.15% | 6 | DD stop | 0.598 | 529 | 13.57% | 0.319 | 0.000 | 0.358 | 0.889 |
| [G33 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_a1ef4852524180cb144a.json) | expression\_v1 — ema, sma, volume\_ratio, roc | ai | 0.853 | -346.200 | 10.06% | 35 | DD stop | 0.655 | 3851 | 63.37% | 0.867 | 0.853 | 1.179 | 0.513 |
| [G33 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_1564c4cdc9661e5bcc9b.json) | channel\_breakout\_12 | bounded\_fallback | 0.398 | -672.882 | 11.21% | 16 | DD stop | 0.605 | 561 | 14.08% | 0.381 | 0.398 | 0.878 | 0.138 |
| [G33 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_ea4eda8ae00cabaeeb1b.json) | channel\_breakout\_12 | bounded\_fallback | 0.407 | -379.276 | 10.42% | 8 | DD stop | 0.640 | 630 | 14.41% | 0.339 | 0.407 | 0.767 | 0.000 |
| [G33 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_c15fd323b23ab8915d5a.json) | expression\_v1 — ema, sma, volume\_ratio, roc | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G33 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_3c5908d179016c4c8e72.json) | expression\_v1 — ema, sma, volume\_ratio, roc, atr | ai | 1.286 | 326.739 | 10.35% | 18 | DD stop | 0.706 | 3874 | 56.06% | 1.152 | 1.286 | 0.531 | 0.465 |
| [G33 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_18f5efd7e217107edb0a.json) | trend\_retest | bounded\_fallback | 0.264 | -637.761 | 10.63% | 11 | DD stop | 0.520 | 294 | 9.70% | 0.250 | 0.264 | 0.470 | 0.543 |
| [G33 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_177f8469eae37cd15020.json) | expression\_v1 — ema, ema, volume\_ratio, atr | ai | 0.294 | -437.259 | 10.02% | 7 | DD stop | 0.643 | 4064 | 66.57% | 0.678 | 0.294 | 0.311 | 0.586 |
| [G33 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_4ec25bb29fd77aaf696d.json) | trend\_retest | bounded\_fallback | 0.000 | -622.094 | 10.37% | 7 | DD stop | 0.553 | 542 | 15.69% | 0.000 | 0.000 | 0.418 | 0.558 |
| [G33 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_554ea38e2f138b769c3e.json) | trend\_retest | bounded\_fallback | 0.409 | -630.205 | 10.50% | 15 | DD stop | 0.645 | 346 | 8.18% | 0.319 | 0.409 | 0.452 | 0.752 |
| [G33 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_a29603ebb64d79ca4086.json) | channel\_breakout\_12 | bounded\_fallback | 0.163 | -558.991 | 10.04% | 8 | DD stop | 0.621 | 1224 | 27.67% | 0.297 | 0.163 | 0.390 | 0.244 |
| [G33 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_033/experiment_19dc7c521bbfc3a346fa.json) | expression\_v1 — ema, sma, volume\_ratio, roc | ai | 1.286 | 326.739 | 10.35% | 18 | DD stop | 0.706 | 3874 | 56.06% | 1.152 | 1.286 | 0.531 | 0.465 |

#### Generasi 32 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G32 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_adf5b1afee5532e7e87c.json) | trend\_retest | bounded\_fallback | 0.000 | -608.819 | 10.15% | 6 | DD stop | 0.527 | 369 | 11.82% | 0.326 | 0.000 | 0.589 | 0.451 |
| [G32 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_509b0509476c1e63bafc.json) | channel\_breakout\_12 | bounded\_fallback | 0.231 | -543.763 | 11.47% | 8 | DD stop | 0.609 | 935 | 22.46% | 0.332 | 0.231 | 0.364 | 0.260 |
| [G32 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_762bcb0c540475f2b3ee.json) | trend\_impulse | bounded\_fallback | 0.563 | -391.425 | 10.27% | 13 | DD stop | 0.655 | 512 | 11.56% | 0.383 | 0.563 | 0.600 | 0.000 |
| [G32 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_f4176f947e5cac9d8aca.json) | channel\_breakout\_6 | bounded\_fallback | 0.148 | -680.022 | 11.37% | 9 | DD stop | 0.617 | 789 | 18.79% | 0.158 | 0.148 | 0.276 | 0.137 |
| [G32 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_dcf69d21254202fe513d.json) | channel\_breakout\_6 | bounded\_fallback | 0.127 | -603.643 | 10.06% | 8 | DD stop | 0.665 | 1559 | 29.09% | 0.114 | 0.127 | 0.577 | 0.142 |
| [G32 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_5ad9302c8a98e6f11a96.json) | expression\_v1 — ema, sma, volume\_sma, volume\_ratio | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G32 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_ca06a81696a612f411b1.json) | channel\_breakout\_6 | bounded\_fallback | 0.338 | -630.390 | 11.22% | 13 | DD stop | 0.597 | 1110 | 26.36% | 0.305 | 0.338 | 0.486 | 0.239 |
| [G32 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_00e44b0c153c9ed5c455.json) | channel\_breakout\_12 | bounded\_fallback | 0.828 | -207.581 | 10.06% | 20 | DD stop | 0.669 | 514 | 11.22% | 0.505 | 0.828 | 0.791 | 0.556 |
| [G32 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_a80e2e129bb5d586803d.json) | trend\_impulse | bounded\_fallback | 0.520 | -354.739 | 10.08% | 10 | DD stop | 0.642 | 1138 | 24.05% | 0.285 | 0.520 | 0.651 | 0.251 |
| [G32 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_22f1ffaf9b8c22329689.json) | trend\_impulse | bounded\_fallback | 0.183 | -591.701 | 10.13% | 8 | DD stop | 0.697 | 488 | 9.62% | 0.187 | 0.183 | 0.547 | 0.000 |
| [G32 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_736c7d97ec538e3b6a92.json) | trend\_impulse | bounded\_fallback | 0.528 | -484.868 | 11.20% | 14 | DD stop | 0.624 | 452 | 11.36% | 0.513 | 0.528 | 0.746 | 0.380 |
| [G32 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_032/experiment_3156200b0171cad79d41.json) | channel\_breakout\_6 | bounded\_fallback | 0.473 | -626.735 | 10.45% | 17 | DD stop | 0.675 | 753 | 14.82% | 0.449 | 0.473 | 0.789 | 0.258 |

#### Generasi 31 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G31 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_7407365b089f6dcaea97.json) | trend\_impulse | bounded\_fallback | 0.295 | -597.835 | 10.27% | 10 | DD stop | 0.678 | 611 | 12.38% | 0.298 | 0.295 | 0.635 | 0.000 |
| [G31 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_b1b6407ff7c20b2962b4.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -617.717 | 10.30% | 6 | DD stop | 0.628 | 420 | 10.24% | 0.000 | 0.000 | 0.574 | 0.383 |
| [G31 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_05422363b66c3c794eed.json) | channel\_breakout\_6 | bounded\_fallback | 0.129 | -592.620 | 11.18% | 8 | DD stop | 0.628 | 1408 | 30.10% | 0.126 | 0.129 | 0.582 | 0.253 |
| [G31 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_8ff1a4a127e68083474e.json) | channel\_breakout\_12 | bounded\_fallback | 0.657 | -335.905 | 10.35% | 15 | DD stop | 0.657 | 540 | 12.24% | 0.464 | 0.657 | 0.750 | 0.000 |
| [G31 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_8b69b89e7a42b7fc8a8d.json) | expression\_v1 — ema, sma, volume\_sma, volume\_ratio | ai | 1.015 | 15.152 | 10.71% | 15 | DD stop | 0.736 | 3943 | 54.80% | 0.902 | 1.015 | 0.344 | 0.875 |
| [G31 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_7585e24516ba0b3221ca.json) | channel\_breakout\_6 | bounded\_fallback | 0.150 | -669.788 | 11.20% | 9 | DD stop | 0.616 | 898 | 20.82% | 0.145 | 0.150 | 0.397 | 0.336 |
| [G31 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_b877f9e3d5b51012efeb.json) | trend\_impulse | bounded\_fallback | 0.475 | -599.671 | 11.41% | 15 | DD stop | 0.663 | 516 | 11.56% | 0.475 | 0.475 | 0.746 | 0.307 |
| [G31 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_39e8bbac0753c70def90.json) | trend\_impulse | bounded\_fallback | 0.297 | -635.550 | 10.86% | 11 | DD stop | 0.661 | 361 | 8.07% | 0.309 | 0.297 | 0.505 | 0.765 |
| [G31 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_c1e3da7b29b59e770fbd.json) | channel\_breakout\_12 | bounded\_fallback | 0.144 | -648.672 | 10.81% | 9 | DD stop | 0.626 | 1375 | 29.37% | 0.146 | 0.144 | 0.431 | 0.261 |
| [G31 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_b2edd52d57de72d23d50.json) | trend\_impulse | bounded\_fallback | 0.718 | -326.855 | 10.00% | 17 | DD stop | 0.642 | 550 | 12.69% | 0.647 | 0.718 | 0.839 | 0.154 |
| [G31 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_81bf132f695acae7955b.json) | channel\_breakout\_12 | bounded\_fallback | 0.163 | -558.991 | 10.04% | 8 | DD stop | 0.604 | 1102 | 26.16% | 0.297 | 0.163 | 0.350 | 0.244 |
| [G31 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_031/experiment_c7d9581c450ff7f26945.json) | channel\_breakout\_6 | bounded\_fallback | 0.336 | -615.569 | 10.26% | 13 | DD stop | 0.589 | 547 | 14.65% | 0.317 | 0.336 | 0.540 | 0.000 |

#### Generasi 30 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G30 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_ca520eb6d3183a5b6102.json) | channel\_breakout\_12 | bounded\_fallback | 0.522 | -455.039 | 10.12% | 14 | DD stop | 0.558 | 464 | 13.66% | 0.455 | 0.522 | 0.847 | 0.491 |
| [G30 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_cb8e1a23e0782e81d085.json) | trend\_retest | bounded\_fallback | 0.000 | -624.560 | 10.41% | 7 | DD stop | 0.620 | 1093 | 24.46% | 0.000 | 0.000 | 0.644 | 0.413 |
| [G30 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_e09e6339153dc6879be8.json) | expression\_v1 — ema, sma, volume\_sma, volume\_ratio | ai | 1.015 | 15.152 | 10.71% | 15 | DD stop | 0.736 | 3943 | 54.80% | 0.902 | 1.015 | 0.344 | 0.875 |
| [G30 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_8a226d6fb7830ff6da84.json) | trend\_impulse | bounded\_fallback | 0.510 | -484.453 | 11.76% | 14 | DD stop | 0.666 | 519 | 11.34% | 0.369 | 0.510 | 0.600 | 0.000 |
| [G30 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_0571a8ef6fd793665584.json) | channel\_breakout\_12 | bounded\_fallback | 0.146 | -691.507 | 11.56% | 9 | DD stop | 0.606 | 692 | 17.11% | 0.161 | 0.146 | 0.788 | 0.138 |
| [G30 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_1e0cda122670242d5da6.json) | channel\_breakout\_6 | bounded\_fallback | 0.150 | -669.788 | 11.20% | 9 | DD stop | 0.657 | 970 | 19.87% | 0.145 | 0.150 | 0.394 | 0.139 |
| [G30 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_cf201109804ff859a429.json) | trend\_impulse | bounded\_fallback | 0.509 | -632.200 | 10.54% | 18 | DD stop | 0.623 | 582 | 14.40% | 0.498 | 0.509 | 0.746 | 0.307 |
| [G30 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_4d6ea42a953b414d9e27.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -649.070 | 10.82% | 7 | DD stop | 0.629 | 477 | 11.46% | 0.000 | 0.000 | 0.602 | 0.000 |
| [G30 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_1322e1e4b7136fa87f7f.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -605.911 | 10.10% | 6 | DD stop | 0.595 | 610 | 15.74% | 0.000 | 0.000 | 0.669 | 0.148 |
| [G30 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_f9d9b0c1b66aca9ad3e4.json) | channel\_breakout\_12 | bounded\_fallback | 0.566 | -557.973 | 10.60% | 19 | DD stop | 0.607 | 507 | 13.17% | 0.407 | 0.566 | 0.750 | 0.000 |
| [G30 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_04cfa968dd6c9c04f204.json) | expression\_v1 — ema, sma, volume\_sma, volume\_sma | ai | 0.583 | -409.358 | 10.25% | 13 | DD stop | 0.662 | 3510 | 61.94% | 0.889 | 0.583 | 1.444 | 0.238 |
| [G30 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_030/experiment_139132bbf7ff1a49a68c.json) | trend\_impulse | bounded\_fallback | 0.293 | -646.135 | 11.03% | 11 | DD stop | 0.659 | 475 | 10.47% | 0.290 | 0.293 | 0.702 | 0.353 |

#### Generasi 29 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G29 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_48db47e43671a2d30057.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G29 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_46c7fa94b13f3d8fc5c4.json) | channel\_breakout\_12 | bounded\_fallback | 0.146 | -691.507 | 11.56% | 9 | DD stop | 0.656 | 897 | 18.89% | 0.161 | 0.146 | 0.665 | 0.134 |
| [G29 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_baedc65f32769938b263.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G29 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_d1317e264ab9b286ec72.json) | expression\_v1 — ema, sma, volume\_sma | ai | 0.614 | -442.632 | 10.04% | 16 | DD stop | 0.769 | 467 | 8.37% | 0.614 | 0.614 | 0.000 | 0.891 |
| [G29 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_d442eb074494c97d02d7.json) | trend\_retest | bounded\_fallback | 0.000 | -673.856 | 11.23% | 7 | DD stop | 0.568 | 619 | 17.02% | 0.000 | 0.000 | 0.418 | 0.652 |
| [G29 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_2de7fffa6c68305defc0.json) | trend\_retest | bounded\_fallback | 0.000 | -604.486 | 10.07% | 6 | DD stop | 0.507 | 423 | 14.09% | 0.369 | 0.000 | 0.288 | 0.596 |
| [G29 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_8e40ecdfa97cf8a21f76.json) | trend\_impulse | bounded\_fallback | 0.178 | -611.528 | 10.19% | 8 | DD stop | 0.623 | 588 | 14.52% | 0.501 | 0.178 | 0.746 | 0.307 |
| [G29 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_8975dd951a03d01cb76b.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -606.799 | 10.11% | 6 | DD stop | 0.619 | 856 | 19.88% | 0.000 | 0.000 | 0.466 | 0.343 |
| [G29 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_c4045ce4039f04971d87.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.060 | 58.651 | 10.02% | 15 | DD stop | 0.707 | 4228 | 61.22% | 1.000 | 1.060 | 0.329 | 0.905 |
| [G29 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_86757c0573bb311049c7.json) | channel\_breakout\_6 | bounded\_fallback | 0.121 | -641.423 | 10.69% | 8 | DD stop | 0.671 | 1616 | 29.60% | 0.115 | 0.121 | 0.467 | 0.253 |
| [G29 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_ce6cca191ba854785a0a.json) | channel\_breakout\_6 | bounded\_fallback | 0.163 | -558.517 | 10.03% | 8 | DD stop | 0.655 | 1268 | 25.00% | 0.141 | 0.163 | 0.483 | 0.334 |
| [G29 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_029/experiment_0263f76e16d8ff7352e4.json) | trend\_impulse | bounded\_fallback | 0.295 | -597.835 | 10.27% | 10 | DD stop | 0.617 | 557 | 13.76% | 0.298 | 0.295 | 0.718 | 0.138 |

#### Generasi 28 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G28 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_7e39bd63568d85b38d4c.json) | trend\_retest | bounded\_fallback | 0.156 | -638.766 | 10.65% | 9 | DD stop | 0.613 | 718 | 17.79% | 0.332 | 0.156 | 0.317 | 0.543 |
| [G28 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_fe6700a8df3875e3f03b.json) | channel\_breakout\_6 | bounded\_fallback | 0.122 | -632.644 | 10.54% | 8 | DD stop | 0.622 | 1461 | 31.10% | 0.118 | 0.122 | 0.480 | 0.327 |
| [G28 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_1eab6ff8925b57158a00.json) | trend\_retest | bounded\_fallback | 0.000 | -624.560 | 10.41% | 7 | DD stop | 0.617 | 1049 | 23.93% | 0.000 | 0.000 | 0.644 | 0.458 |
| [G28 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_1dfb92c5f8bb18c78e11.json) | expression\_v1 — ema, sma | ai | 1.020 | 31.891 | 10.65% | 25 | DD stop | 0.703 | 4835 | 64.49% | 0.946 | 1.020 | 0.588 | 0.835 |
| [G28 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_5d5870a1b364ab409f19.json) | channel\_breakout\_12 | bounded\_fallback | 0.249 | -633.068 | 10.55% | 11 | DD stop | 0.593 | 464 | 12.30% | 0.243 | 0.249 | 0.700 | 0.565 |
| [G28 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_bd119479cb780e9e9cee.json) | trend\_impulse | bounded\_fallback | 0.595 | -445.582 | 10.57% | 16 | DD stop | 0.592 | 508 | 13.88% | 0.576 | 0.595 | 0.746 | 0.151 |
| [G28 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_265aec0439b0dd2cd5d9.json) | expression\_v1 — ema, sma, volume\_sma | ai | 1.276 | 227.869 | 10.80% | 13 | DD stop | 0.820 | 2535 | 32.31% | 1.106 | 1.276 | 0.980 | 0.772 |
| [G28 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_a036b041f35eaee4a90b.json) | trend\_retest | bounded\_fallback | 0.417 | -611.368 | 10.92% | 14 | DD stop | 0.611 | 326 | 8.60% | 0.312 | 0.417 | 0.302 | 0.790 |
| [G28 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_6858f800fa31f8e2248b.json) | channel\_breakout\_12 | bounded\_fallback | 0.163 | -558.991 | 10.04% | 8 | DD stop | 0.573 | 1022 | 26.49% | 0.297 | 0.163 | 0.390 | 0.244 |
| [G28 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_a185269b79a6f0f8094b.json) | channel\_breakout\_6 | bounded\_fallback | 0.238 | -670.546 | 11.18% | 11 | DD stop | 0.627 | 581 | 13.77% | 0.243 | 0.238 | 0.663 | 0.397 |
| [G28 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_f03b30d4c15eeb4f8cde.json) | channel\_breakout\_12 | bounded\_fallback | 0.729 | -360.158 | 11.00% | 20 | DD stop | 0.530 | 691 | 21.21% | 0.625 | 0.729 | 0.347 | 0.147 |
| [G28 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_028/experiment_11dc6840e9ec250141b9.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -604.008 | 10.07% | 6 | DD stop | 0.642 | 901 | 19.46% | 0.000 | 0.000 | 0.324 | 0.344 |

#### Generasi 27 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G27 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_f7f3b476a60c57abb946.json) | trend\_impulse | bounded\_fallback | 0.298 | -591.898 | 10.17% | 10 | DD stop | 0.681 | 790 | 15.47% | 0.297 | 0.298 | 0.735 | 0.153 |
| [G27 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_a3460a8af9ce1419db35.json) | channel\_breakout\_12 | bounded\_fallback | 0.193 | -493.985 | 10.01% | 7 | DD stop | 0.623 | 732 | 17.50% | 0.332 | 0.193 | 0.742 | 0.142 |
| [G27 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_cdf63cd8739e6c480a39.json) | expression\_v1 — ema, sma | ai | 0.706 | -349.016 | 11.37% | 17 | DD stop | 0.677 | 3454 | 54.26% | 0.742 | 0.706 | 0.284 | 0.444 |
| [G27 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_4ac3c2a766d1787a8a9a.json) | trend\_impulse | bounded\_fallback | 0.393 | -388.049 | 10.22% | 8 | DD stop | 0.619 | 631 | 15.32% | 0.381 | 0.393 | 0.823 | 0.154 |
| [G27 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_929a74440ddaf297c06a.json) | expression\_v1 — ema, sma | ai | 0.656 | -320.795 | 11.26% | 13 | DD stop | 0.695 | 4618 | 63.62% | 1.016 | 0.656 | 0.591 | 0.833 |
| [G27 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_09c611f86341fe478679.json) | channel\_breakout\_6 | bounded\_fallback | 0.122 | -632.644 | 10.54% | 8 | DD stop | 0.658 | 1510 | 29.04% | 0.118 | 0.122 | 0.577 | 0.253 |
| [G27 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_19effeaf6e5cfdade263.json) | expression\_v1 — ema, sma, volume\_sma | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G27 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_8ad61854c829b87504f1.json) | trend\_retest | bounded\_fallback | 0.187 | -681.169 | 11.35% | 10 | DD stop | 0.545 | 217 | 7.22% | 0.110 | 0.187 | 0.544 | 0.688 |
| [G27 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_9c57d7a3f374436b4779.json) | channel\_breakout\_6 | bounded\_fallback | 0.160 | -572.440 | 10.26% | 8 | DD stop | 0.644 | 1218 | 25.04% | 0.354 | 0.160 | 0.482 | 0.346 |
| [G27 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_f3ba63b6bde9ac95dcd5.json) | channel\_breakout\_12 | bounded\_fallback | 0.163 | -558.991 | 10.04% | 8 | DD stop | 0.592 | 1135 | 27.77% | 0.297 | 0.163 | 0.375 | 0.244 |
| [G27 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_eb7504d8cd45b4ee9044.json) | expression\_v1 — ema, sma | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G27 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_027/experiment_d7870072ce629311075a.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -619.118 | 10.32% | 6 | DD stop | 0.675 | 477 | 9.93% | 0.000 | 0.000 | 0.715 | 0.000 |

#### Generasi 26 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G26 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_2ad724eaef03626aa535.json) | channel\_breakout\_12 | bounded\_fallback | 0.193 | -493.985 | 10.01% | 7 | DD stop | 0.638 | 697 | 15.93% | 0.332 | 0.193 | 0.884 | 0.147 |
| [G26 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_c045c5c84fc0653fa666.json) | trend\_retest | bounded\_fallback | 0.146 | -689.779 | 11.50% | 9 | DD stop | 0.622 | 762 | 17.97% | 0.152 | 0.146 | 0.317 | 0.497 |
| [G26 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_1b34467ff2813c02e661.json) | expression\_v1 — ema, sma | ai | 0.356 | -342.398 | 10.26% | 7 | DD stop | 0.627 | 3096 | 56.92% | 0.217 | 0.356 | 0.441 | 0.185 |
| [G26 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_87b159c5a985d46acb70.json) | channel\_breakout\_12 | bounded\_fallback | 0.625 | -368.206 | 10.41% | 15 | DD stop | 0.602 | 558 | 14.49% | 0.555 | 0.625 | 0.712 | 0.142 |
| [G26 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_7ca23a5a93a092811594.json) | channel\_breakout\_12 | bounded\_fallback | 0.111 | -684.716 | 11.41% | 9 | DD stop | 0.619 | 371 | 9.42% | 0.114 | 0.111 | 0.821 | 0.620 |
| [G26 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_0e848fab7d3a0a5a7ee8.json) | channel\_breakout\_6 | bounded\_fallback | 0.159 | -627.218 | 10.49% | 8 | DD stop | 0.633 | 998 | 21.80% | 0.159 | 0.159 | 0.406 | 0.322 |
| [G26 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_158c422e1c225684310d.json) | expression\_v1 — ema, sma | ai | 1.286 | 326.739 | 10.35% | 18 | DD stop | 0.706 | 3874 | 56.06% | 1.152 | 1.286 | 0.531 | 0.465 |
| [G26 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_7757703ada68f8046e72.json) | trend\_impulse | bounded\_fallback | 0.641 | -456.112 | 11.54% | 18 | DD stop | 0.709 | 656 | 12.30% | 0.612 | 0.641 | 0.705 | 0.153 |
| [G26 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_5d564ab3cbc3444f38d5.json) | channel\_breakout\_12 | bounded\_fallback | 0.449 | -470.767 | 10.23% | 12 | DD stop | 0.585 | 349 | 9.95% | 0.419 | 0.449 | 0.508 | 0.706 |
| [G26 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_4aceae510594c1495b26.json) | trend\_retest | bounded\_fallback | 0.417 | -611.368 | 10.92% | 14 | DD stop | 0.609 | 317 | 8.39% | 0.312 | 0.417 | 0.000 | 0.750 |
| [G26 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_d4bc152051e42f4f01c0.json) | channel\_breakout\_6 | bounded\_fallback | 0.439 | -331.650 | 11.34% | 8 | DD stop | 0.650 | 742 | 16.29% | 0.173 | 0.439 | 0.505 | 0.000 |
| [G26 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_026/experiment_e904effcec491f73ad31.json) | trend\_impulse | bounded\_fallback | 0.297 | -594.689 | 10.21% | 10 | DD stop | 0.645 | 711 | 15.84% | 0.286 | 0.297 | 0.718 | 0.278 |

#### Generasi 25 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G25 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_6cb6c5fbf593f70c34bb.json) | trend\_retest | bounded\_fallback | 0.000 | -600.677 | 10.01% | 6 | DD stop | 0.537 | 424 | 13.10% | 0.000 | 0.000 | 0.424 | 0.266 |
| [G25 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_5bb2693c077fc80abcfc.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -672.794 | 11.21% | 7 | DD stop | 0.660 | 541 | 11.67% | 0.000 | 0.000 | 0.767 | 0.000 |
| [G25 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_608ae69c2724c9d3bc6d.json) | channel\_breakout\_12 | bounded\_fallback | 0.587 | -521.066 | 10.75% | 19 | DD stop | 0.624 | 413 | 10.35% | 0.508 | 0.587 | 0.523 | 0.653 |
| [G25 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_ac9eae6f788e20914f0f.json) | trend\_impulse | bounded\_fallback | 0.180 | -605.165 | 10.09% | 8 | DD stop | 0.611 | 1027 | 24.13% | 0.159 | 0.180 | 0.468 | 0.419 |
| [G25 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_514e2874e803742adbc2.json) | channel\_breakout\_12 | bounded\_fallback | 0.149 | -619.224 | 10.32% | 8 | DD stop | 0.601 | 955 | 23.31% | 0.149 | 0.149 | 0.360 | 0.288 |
| [G25 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_9fd1165a5da920c7d33d.json) | trend\_retest | bounded\_fallback | 0.000 | -624.560 | 10.41% | 7 | DD stop | 0.575 | 1243 | 30.57% | 0.000 | 0.000 | 0.485 | 0.416 |
| [G25 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_a3eab86705356fb1388f.json) | trend\_impulse | bounded\_fallback | 0.378 | -624.223 | 10.40% | 13 | DD stop | 0.616 | 423 | 10.87% | 0.368 | 0.378 | 0.505 | 0.398 |
| [G25 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_3da5500c7946e43ee404.json) | trend\_retest | bounded\_fallback | 0.000 | -624.560 | 10.41% | 7 | DD stop | 0.600 | 1229 | 28.55% | 0.000 | 0.000 | 0.485 | 0.417 |
| [G25 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_c9803d8173f79d2ff3cd.json) | trend\_retest | bounded\_fallback | 0.388 | -600.652 | 10.01% | 13 | DD stop | 0.515 | 353 | 11.64% | 0.312 | 0.388 | 0.509 | 0.685 |
| [G25 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_a9b867203f277cecf968.json) | trend\_impulse | bounded\_fallback | 0.744 | -383.915 | 11.15% | 23 | DD stop | 0.612 | 623 | 15.51% | 0.681 | 0.744 | 0.823 | 0.154 |
| [G25 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_afd98a5367ad6d99081d.json) | trend\_retest | bounded\_fallback | 0.000 | -661.870 | 11.03% | 7 | DD stop | 0.578 | 657 | 17.83% | 0.000 | 0.000 | 0.597 | 0.551 |
| [G25 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_025/experiment_21ed74cdf9a959cba76c.json) | trend\_retest | bounded\_fallback | 0.000 | -623.461 | 10.39% | 6 | DD stop | 0.583 | 625 | 16.50% | 0.000 | 0.000 | 0.254 | 0.590 |

#### Generasi 24 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G24 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_806b15d111ea1d895edf.json) | channel\_breakout\_6 | bounded\_fallback | 0.160 | -572.440 | 10.26% | 8 | DD stop | 0.685 | 1244 | 22.60% | 0.357 | 0.160 | 0.483 | 0.239 |
| [G24 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_529b418cd16371c6478f.json) | channel\_breakout\_6 | bounded\_fallback | 0.149 | -676.722 | 11.32% | 9 | DD stop | 0.594 | 692 | 17.81% | 0.158 | 0.149 | 0.276 | 0.137 |
| [G24 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_3d0aa810051a42d3afd5.json) | trend\_impulse | bounded\_fallback | 0.272 | -672.058 | 11.50% | 11 | DD stop | 0.649 | 742 | 16.27% | 0.283 | 0.272 | 0.721 | 0.278 |
| [G24 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_18cc2d3fb6c3ced79695.json) | trend\_retest | bounded\_fallback | 0.362 | -605.908 | 10.10% | 13 | DD stop | 0.534 | 418 | 12.95% | 0.328 | 0.362 | 0.358 | 0.669 |
| [G24 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_55d8476a03ef3e918002.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 0.835 | -277.915 | 10.29% | 24 | DD stop | 0.657 | 2944 | 52.13% | 0.960 | 0.835 | 0.569 | 0.000 |
| [G24 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_e8deb7976ef3af6d51b8.json) | channel\_breakout\_12 | bounded\_fallback | 0.684 | -410.453 | 11.24% | 20 | DD stop | 0.689 | 618 | 12.40% | 0.498 | 0.684 | 0.763 | 0.000 |
| [G24 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_fb80e67a8903729ee2f7.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 0.930 | -97.243 | 10.91% | 21 | DD stop | 0.722 | 2221 | 35.64% | 0.850 | 0.930 | 0.000 | 0.549 |
| [G24 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_af71e209a3ba4c2c447b.json) | trend\_retest | bounded\_fallback | 0.000 | -661.870 | 11.03% | 7 | DD stop | 0.583 | 676 | 18.07% | 0.000 | 0.000 | 0.597 | 0.551 |
| [G24 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_571aa1941ab79a4e2734.json) | channel\_breakout\_12 | bounded\_fallback | 0.544 | -611.599 | 11.48% | 20 | DD stop | 0.644 | 603 | 13.83% | 0.400 | 0.544 | 0.784 | 0.000 |
| [G24 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_c68d62593b64a00de4b0.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 0.835 | -277.915 | 10.29% | 24 | DD stop | 0.657 | 2944 | 52.13% | 0.960 | 0.835 | 0.569 | 0.000 |
| [G24 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_13d50dfcd9a4bf0b5a0f.json) | trend\_impulse | bounded\_fallback | 0.373 | -636.352 | 10.61% | 13 | DD stop | 0.619 | 428 | 10.91% | 0.366 | 0.373 | 0.505 | 0.398 |
| [G24 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_024/experiment_57f4c198d4c41d1e2671.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -678.600 | 11.31% | 7 | DD stop | 0.586 | 507 | 13.72% | 0.000 | 0.000 | 0.583 | 0.000 |

#### Generasi 23 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G23 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_7c76dd37b02d8957ca94.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 0.930 | -97.243 | 10.91% | 21 | DD stop | 0.722 | 2221 | 35.64% | 0.850 | 0.930 | 0.000 | 0.549 |
| [G23 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_bed04231ff0a0fa21889.json) | trend\_retest | bounded\_fallback | 0.112 | -620.971 | 10.35% | 8 | DD stop | 0.573 | 247 | 7.36% | 0.108 | 0.112 | 0.461 | 0.641 |
| [G23 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_d529968a729d9ca26361.json) | trend\_retest | bounded\_fallback | 0.000 | -608.819 | 10.15% | 6 | DD stop | 0.618 | 489 | 12.01% | 0.448 | 0.000 | 0.580 | 0.831 |
| [G23 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_98793f27af89c2a0e7bc.json) | channel\_breakout\_12 | bounded\_fallback | 0.231 | -543.763 | 11.47% | 8 | DD stop | 0.581 | 863 | 22.55% | 0.332 | 0.231 | 0.364 | 0.294 |
| [G23 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_fffa5a49b222d5c14407.json) | trend\_impulse | bounded\_fallback | 0.653 | -441.659 | 10.19% | 18 | DD stop | 0.677 | 620 | 12.74% | 0.583 | 0.653 | 0.850 | 0.278 |
| [G23 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_ca97d87b9970d7742bb8.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 0.930 | -97.243 | 10.91% | 21 | DD stop | 0.722 | 2221 | 35.64% | 0.850 | 0.930 | 0.000 | 0.549 |
| [G23 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_d55fbbcff091cc7ab5a6.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -605.025 | 10.08% | 7 | DD stop | 0.569 | 241 | 7.25% | 0.000 | 0.000 | 0.717 | 0.636 |
| [G23 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_cdaf4f365012d4461f71.json) | trend\_impulse | bounded\_fallback | 0.163 | -679.532 | 11.33% | 9 | DD stop | 0.610 | 974 | 23.39% | 0.162 | 0.163 | 0.460 | 0.418 |
| [G23 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_330c8912a88f841726ac.json) | channel\_breakout\_6 | bounded\_fallback | 0.131 | -583.890 | 11.04% | 8 | DD stop | 0.612 | 1154 | 26.58% | 0.127 | 0.131 | 0.496 | 0.253 |
| [G23 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_1c2bc35e9b33efa15c24.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -670.773 | 11.18% | 7 | DD stop | 0.574 | 329 | 9.53% | 0.000 | 0.000 | 0.472 | 0.600 |
| [G23 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_6b05b26f40227a45eb2f.json) | trend\_retest | bounded\_fallback | 0.000 | -608.819 | 10.15% | 6 | DD stop | 0.550 | 365 | 11.01% | 0.328 | 0.000 | 0.520 | 0.650 |
| [G23 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_023/experiment_d52c0323b1942aea4dbe.json) | trend\_impulse | bounded\_fallback | 0.300 | -586.066 | 10.07% | 10 | DD stop | 0.639 | 703 | 15.97% | 0.521 | 0.300 | 0.718 | 0.278 |

#### Generasi 22 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G22 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_7a93fcc64e200e57d321.json) | channel\_breakout\_12 | bounded\_fallback | 0.753 | -343.224 | 10.97% | 22 | DD stop | 0.532 | 820 | 24.33% | 0.689 | 0.753 | 0.344 | 0.136 |
| [G22 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_7389a00deb91f1d83e63.json) | trend\_impulse | bounded\_fallback | 0.326 | -553.840 | 11.19% | 10 | DD stop | 0.619 | 387 | 9.92% | 0.310 | 0.326 | 0.545 | 0.000 |
| [G22 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_01b397c906e12310ef85.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G22 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_53a5c086a87866164ae0.json) | channel\_breakout\_12 | bounded\_fallback | 0.112 | -675.704 | 11.26% | 9 | DD stop | 0.598 | 292 | 8.02% | 0.115 | 0.112 | 0.783 | 0.695 |
| [G22 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_09db9f4d5ffcc6109a22.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -691.286 | 11.52% | 7 | DD stop | 0.604 | 761 | 18.72% | 0.000 | 0.000 | 0.566 | 0.146 |
| [G22 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_d79c509455854b567d78.json) | trend\_retest | bounded\_fallback | 0.000 | -623.461 | 10.39% | 6 | DD stop | 0.580 | 660 | 17.46% | 0.000 | 0.000 | 0.418 | 0.665 |
| [G22 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_3158fde75e55059aa114.json) | trend\_retest | bounded\_fallback | 0.000 | -674.102 | 11.24% | 7 | DD stop | 0.611 | 918 | 21.53% | 0.000 | 0.000 | 0.644 | 0.640 |
| [G22 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_1c9fc07d8ce764d41c21.json) | channel\_breakout\_12 | bounded\_fallback | 0.690 | -509.530 | 10.31% | 26 | DD stop | 0.583 | 901 | 23.11% | 0.667 | 0.690 | 0.357 | 0.137 |
| [G22 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_5226d7f4c9720b4fa58c.json) | channel\_breakout\_12 | bounded\_fallback | 0.378 | -427.062 | 11.22% | 9 | DD stop | 0.635 | 613 | 14.26% | 0.158 | 0.378 | 0.814 | 0.000 |
| [G22 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_29446af72bf4732020fd.json) | trend\_retest | bounded\_fallback | 0.000 | -622.094 | 10.37% | 7 | DD stop | 0.549 | 517 | 15.17% | 0.000 | 0.000 | 0.254 | 0.558 |
| [G22 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_d4d5a9a64df03a15cc2e.json) | channel\_breakout\_12 | bounded\_fallback | 0.411 | -670.017 | 11.17% | 16 | DD stop | 0.571 | 409 | 11.77% | 0.432 | 0.411 | 0.630 | 0.741 |
| [G22 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_022/experiment_f91ab1617c34ee0064e9.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 1.246 | 386.041 | 10.89% | 24 | DD stop | 0.674 | 4141 | 62.98% | 1.071 | 1.246 | 1.051 | 0.556 |

#### Generasi 21 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G21 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_095debc96ec1a2d9f9ba.json) | channel\_breakout\_6 | bounded\_fallback | 0.463 | -652.692 | 10.88% | 17 | DD stop | 0.641 | 680 | 15.12% | 0.469 | 0.463 | 0.619 | 0.258 |
| [G21 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_0d26766dba09fe91a97e.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 1.286 | 326.739 | 10.35% | 18 | DD stop | 0.706 | 3874 | 56.06% | 1.152 | 1.286 | 0.531 | 0.465 |
| [G21 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_2c343918af70df00638c.json) | trend\_impulse | bounded\_fallback | 0.429 | -353.276 | 10.02% | 8 | DD stop | 0.651 | 1104 | 22.91% | 0.174 | 0.429 | 0.636 | 0.352 |
| [G21 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_40635f2b721e6fbe4fdf.json) | channel\_breakout\_6 | bounded\_fallback | 0.516 | -505.015 | 10.23% | 15 | DD stop | 0.564 | 475 | 13.81% | 0.392 | 0.516 | 0.380 | 0.735 |
| [G21 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_84b4f640978d1cd05688.json) | trend\_impulse | bounded\_fallback | 0.389 | -393.299 | 10.30% | 8 | DD stop | 0.598 | 1046 | 25.47% | 0.339 | 0.389 | 0.744 | 0.252 |
| [G21 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_f92615f28cf41a6ed2e8.json) | channel\_breakout\_6 | bounded\_fallback | 0.190 | -503.434 | 10.16% | 7 | DD stop | 0.618 | 895 | 20.86% | 0.171 | 0.190 | 0.406 | 0.000 |
| [G21 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_63f23561c01d6b666584.json) | expression\_v1 — ema, ema, volume\_ratio, donchian\_high, donchian\_low | ai | 0.656 | -320.795 | 11.26% | 13 | DD stop | 0.695 | 4618 | 63.62% | 1.016 | 0.656 | 0.591 | 0.833 |
| [G21 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_1b0260848c63acb480de.json) | trend\_impulse | bounded\_fallback | 0.520 | -354.739 | 10.08% | 10 | DD stop | 0.618 | 1150 | 26.20% | 0.285 | 0.520 | 0.555 | 0.352 |
| [G21 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_47241943630caf273c79.json) | trend\_impulse | bounded\_fallback | 0.715 | -153.349 | 10.18% | 8 | DD stop | 0.614 | 1046 | 24.29% | 0.377 | 0.715 | 0.736 | 0.252 |
| [G21 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_28b03d51688db68ed3ec.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -613.776 | 10.23% | 6 | DD stop | 0.612 | 392 | 10.08% | 0.000 | 0.000 | 0.579 | 0.740 |
| [G21 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_b0e201d4ce562d61489a.json) | trend\_retest | bounded\_fallback | 0.000 | -674.835 | 11.25% | 7 | DD stop | 0.599 | 1043 | 24.83% | 0.000 | 0.000 | 0.487 | 0.567 |
| [G21 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_021/experiment_dfc8ac18c63502976908.json) | expression\_v1 — ema, ema, volume\_ratio, rsi, atr | ai | 1.074 | 102.160 | 10.08% | 21 | DD stop | 0.711 | 4156 | 57.27% | 1.008 | 1.074 | 0.616 | 0.928 |

#### Generasi 20 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G20 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_bdd49b143c80e9aba40b.json) | trend\_retest | bounded\_fallback | 0.000 | -629.242 | 10.49% | 7 | DD stop | 0.593 | 840 | 20.95% | 0.000 | 0.000 | 0.644 | 0.640 |
| [G20 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_5ef62ab29fcc23a0557e.json) | trend\_retest | bounded\_fallback | 0.000 | -674.102 | 11.24% | 7 | DD stop | 0.582 | 992 | 25.04% | 0.000 | 0.000 | 0.487 | 0.633 |
| [G20 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_05bc9fc668bb605874f4.json) | trend\_impulse | bounded\_fallback | 0.440 | -481.461 | 10.01% | 12 | DD stop | 0.597 | 364 | 10.00% | 0.402 | 0.440 | 0.410 | 0.674 |
| [G20 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_9e2c14a700eeab53c3ec.json) | channel\_breakout\_6 | bounded\_fallback | 0.143 | -528.330 | 10.12% | 7 | DD stop | 0.614 | 1429 | 31.63% | 0.141 | 0.143 | 0.473 | 0.000 |
| [G20 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_08c2879766ad925146c7.json) | channel\_breakout\_6 | bounded\_fallback | 0.621 | -487.108 | 10.58% | 19 | DD stop | 0.625 | 655 | 15.75% | 0.443 | 0.621 | 0.260 | 0.000 |
| [G20 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_9e9668ff36f0ed9310dc.json) | trend\_impulse | bounded\_fallback | 0.178 | -610.640 | 10.18% | 8 | DD stop | 0.611 | 1020 | 23.95% | 0.166 | 0.178 | 0.468 | 0.419 |
| [G20 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_537083fca39d748b2651.json) | channel\_breakout\_12 | bounded\_fallback | 0.146 | -691.507 | 11.56% | 9 | DD stop | 0.635 | 780 | 17.53% | 0.161 | 0.146 | 0.879 | 0.148 |
| [G20 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_fc6cef23f9c78ab74d3e.json) | trend\_impulse | bounded\_fallback | 0.295 | -597.835 | 10.27% | 10 | DD stop | 0.625 | 565 | 13.64% | 0.298 | 0.295 | 0.718 | 0.138 |
| [G20 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_0efe9999d5f48ca577eb.json) | trend\_retest | bounded\_fallback | 0.000 | -633.026 | 10.55% | 7 | DD stop | 0.600 | 962 | 23.40% | 0.000 | 0.000 | 0.644 | 0.458 |
| [G20 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_964966b746fc0b0def54.json) | channel\_breakout\_6 | bounded\_fallback | 0.407 | -377.984 | 10.40% | 8 | DD stop | 0.627 | 725 | 16.92% | 0.277 | 0.407 | 0.252 | 0.000 |
| [G20 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_616faa18d561036d489d.json) | trend\_impulse | bounded\_fallback | 0.704 | -341.309 | 11.33% | 17 | DD stop | 0.669 | 594 | 12.62% | 0.677 | 0.704 | 0.768 | 0.154 |
| [G20 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_020/experiment_23223dcb3e6ca02ee084.json) | channel\_breakout\_6 | bounded\_fallback | 0.126 | -612.422 | 10.21% | 8 | DD stop | 0.641 | 1631 | 32.10% | 0.118 | 0.126 | 0.469 | 0.248 |

#### Generasi 19 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G19 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_827df252e68f4b206b3d.json) | trend\_impulse | bounded\_fallback | 0.554 | -527.211 | 10.76% | 17 | DD stop | 0.592 | 514 | 13.91% | 0.538 | 0.554 | 0.746 | 0.151 |
| [G19 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_146b84e3d6499e7c020d.json) | expression\_v1 — ema, volume\_ratio, choppiness, structure\_break\_up | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G19 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_8c4991a86a6a5402579d.json) | channel\_breakout\_12 | bounded\_fallback | 0.645 | -513.377 | 10.98% | 21 | DD stop | 0.588 | 809 | 20.71% | 0.581 | 0.645 | 0.343 | 0.142 |
| [G19 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_7c813bcb59c3f3182f79.json) | trend\_impulse | bounded\_fallback | 0.298 | -591.898 | 10.17% | 10 | DD stop | 0.640 | 1196 | 25.05% | 0.297 | 0.298 | 0.656 | 0.252 |
| [G19 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_356293989d4be3ae985d.json) | channel\_breakout\_6 | bounded\_fallback | 0.159 | -627.218 | 10.49% | 8 | DD stop | 0.669 | 1073 | 20.92% | 0.159 | 0.159 | 0.469 | 0.247 |
| [G19 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_00ab8b6ba11634b9a8c9.json) | trend\_retest | bounded\_fallback | 0.000 | -655.074 | 10.92% | 7 | DD stop | 0.564 | 199 | 6.32% | 0.000 | 0.000 | 0.489 | 0.634 |
| [G19 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_63c4cf251ed9472b0310.json) | trend\_retest | bounded\_fallback | 0.000 | -600.677 | 10.01% | 6 | DD stop | 0.515 | 451 | 14.64% | 0.000 | 0.000 | 0.288 | 0.260 |
| [G19 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_327976b0060906926989.json) | channel\_breakout\_12 | bounded\_fallback | 0.139 | -672.754 | 11.21% | 9 | DD stop | 0.616 | 1205 | 27.05% | 0.132 | 0.139 | 0.346 | 0.244 |
| [G19 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_e451b157c8e229ae5039.json) | trend\_retest | bounded\_fallback | 0.187 | -681.169 | 11.35% | 10 | DD stop | 0.614 | 226 | 6.37% | 0.110 | 0.187 | 0.757 | 0.788 |
| [G19 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_c0d3d38dca451d8d86ef.json) | trend\_impulse | bounded\_fallback | 0.393 | -388.049 | 10.22% | 8 | DD stop | 0.658 | 681 | 14.63% | 0.381 | 0.393 | 0.702 | 0.154 |
| [G19 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_df3ddbffff6c686221f9.json) | trend\_impulse | bounded\_fallback | 0.577 | -608.678 | 11.37% | 20 | DD stop | 0.690 | 657 | 12.79% | 0.546 | 0.577 | 0.691 | 0.278 |
| [G19 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_019/experiment_efa42dd179927fd91421.json) | trend\_retest | bounded\_fallback | 0.362 | -605.908 | 10.10% | 13 | DD stop | 0.579 | 399 | 11.05% | 0.328 | 0.362 | 0.488 | 0.726 |

#### Generasi 18 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G18 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_dbc5eb01d703e8574428.json) | trend\_impulse | bounded\_fallback | 0.297 | -594.689 | 10.21% | 10 | DD stop | 0.686 | 751 | 14.67% | 0.286 | 0.297 | 0.739 | 0.153 |
| [G18 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_128328ad47a385ddc0fe.json) | expression\_v1 — ema, sma, choppiness, volume\_ratio | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G18 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_bb679d415dca4f9a7916.json) | trend\_impulse | bounded\_fallback | 0.383 | -609.598 | 10.16% | 13 | DD stop | 0.616 | 452 | 11.45% | 0.371 | 0.383 | 0.479 | 0.398 |
| [G18 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_bc444803ebc4cda563f8.json) | trend\_impulse | bounded\_fallback | 0.179 | -609.602 | 10.16% | 8 | DD stop | 0.616 | 458 | 11.58% | 0.371 | 0.179 | 0.479 | 0.398 |
| [G18 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_f1d82a116dd627092136.json) | channel\_breakout\_6 | bounded\_fallback | 0.126 | -612.422 | 10.21% | 8 | DD stop | 0.665 | 1408 | 26.69% | 0.119 | 0.126 | 0.522 | 0.338 |
| [G18 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_dc42d107377b0d398e7e.json) | expression\_v1 — ema, volume\_ratio, choppiness | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G18 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_a9d2890c7162c2bb77eb.json) | channel\_breakout\_12 | bounded\_fallback | 0.452 | -616.540 | 10.28% | 17 | DD stop | 0.590 | 479 | 12.95% | 0.483 | 0.452 | 0.638 | 0.153 |
| [G18 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_e36dfbef007578efd782.json) | expression\_v1 — ema, sma, choppiness, volume\_ratio | ai | 0.875 | -272.164 | 11.65% | 34 | DD stop | 0.482 | 8790 | 95.85% | 0.683 | 0.875 | 0.450 | 1.099 |
| [G18 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_462dbfbaf22a1dd5046b.json) | trend\_impulse | bounded\_fallback | 0.194 | -551.779 | 11.16% | 8 | DD stop | 0.662 | 435 | 9.74% | 0.198 | 0.194 | 0.514 | 0.000 |
| [G18 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_0e41a225d437048b4d24.json) | expression\_v1 — ema, sma, volume\_ratio, choppiness | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G18 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_0631cbf2dde169a95c4e.json) | trend\_impulse | bounded\_fallback | 0.466 | -440.731 | 11.51% | 11 | DD stop | 0.624 | 1200 | 26.60% | 0.290 | 0.466 | 0.659 | 0.352 |
| [G18 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_018/experiment_08ce107220aa243853a8.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -605.911 | 10.10% | 6 | DD stop | 0.613 | 694 | 16.81% | 0.000 | 0.000 | 0.669 | 0.136 |

#### Generasi 17 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G17 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_f694a7822699438bdac5.json) | trend\_impulse | bounded\_fallback | 0.295 | -597.835 | 10.27% | 10 | DD stop | 0.673 | 602 | 12.42% | 0.298 | 0.295 | 0.635 | 0.000 |
| [G17 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_670996fdd2082d32584a.json) | channel\_breakout\_6 | bounded\_fallback | 0.172 | -567.724 | 11.21% | 8 | DD stop | 0.588 | 806 | 20.56% | 0.173 | 0.172 | 0.405 | 0.237 |
| [G17 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_922fc0b3a7506d189171.json) | trend\_retest | bounded\_fallback | 0.425 | -673.672 | 11.23% | 16 | DD stop | 0.573 | 491 | 13.57% | 0.434 | 0.425 | 0.358 | 0.897 |
| [G17 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_8a54ea1856692cca90df.json) | expression\_v1 — ema, sma, choppiness, volume\_ratio | ai | 0.817 | -327.085 | 10.43% | 26 | DD stop | 0.647 | 2392 | 46.89% | 0.815 | 0.817 | 1.077 | 0.177 |
| [G17 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_2542bc4fe358a8612650.json) | channel\_breakout\_12 | bounded\_fallback | 0.193 | -493.985 | 10.01% | 7 | DD stop | 0.595 | 616 | 16.05% | 0.332 | 0.193 | 0.737 | 0.533 |
| [G17 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_6549c3978b1b3337fd18.json) | channel\_breakout\_6 | bounded\_fallback | 0.138 | -505.121 | 10.29% | 7 | DD stop | 0.662 | 728 | 14.97% | 0.314 | 0.138 | 0.585 | 0.360 |
| [G17 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_5fe848cac636772f4dd1.json) | trend\_impulse | bounded\_fallback | 0.513 | -362.945 | 10.29% | 10 | DD stop | 0.623 | 953 | 21.78% | 0.200 | 0.513 | 0.741 | 0.252 |
| [G17 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_c037a7b5a4003b4d8cb1.json) | trend\_impulse | bounded\_fallback | 0.203 | -521.327 | 10.66% | 7 | DD stop | 0.582 | 884 | 23.05% | 0.188 | 0.203 | 0.484 | 0.270 |
| [G17 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_813442f6a9151b7a4a7d.json) | channel\_breakout\_12 | bounded\_fallback | 0.534 | -536.997 | 10.49% | 17 | DD stop | 0.641 | 656 | 14.78% | 0.480 | 0.534 | 0.743 | 0.138 |
| [G17 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_7ec2cb096e98f630c9ad.json) | expression\_v1 — ema, sma | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G17 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_d66124b7bcf1e74e46a3.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -674.982 | 11.25% | 7 | DD stop | 0.674 | 570 | 11.70% | 0.000 | 0.000 | 0.393 | 0.000 |
| [G17 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_017/experiment_96de3b4ee7d0f75bd340.json) | trend\_impulse | bounded\_fallback | 0.167 | -661.230 | 11.28% | 9 | DD stop | 0.640 | 943 | 20.74% | 0.175 | 0.167 | 0.468 | 0.418 |

#### Generasi 16 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G16 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_1a2e11879d2f95274ab0.json) | channel\_breakout\_6 | bounded\_fallback | 0.120 | -648.659 | 10.81% | 8 | DD stop | 0.654 | 1347 | 26.69% | 0.117 | 0.120 | 0.522 | 0.344 |
| [G16 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_4d050982886496d2ee36.json) | trend\_retest | bounded\_fallback | 0.000 | -608.819 | 10.15% | 6 | DD stop | 0.538 | 381 | 11.79% | 0.326 | 0.000 | 0.510 | 0.657 |
| [G16 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_794eca4f573829bc589a.json) | channel\_breakout\_6 | bounded\_fallback | 0.151 | -666.287 | 11.14% | 9 | DD stop | 0.644 | 820 | 17.95% | 0.161 | 0.151 | 0.252 | 0.000 |
| [G16 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_ffd5f9988de67ff1d4e1.json) | expression\_v1 — ema, ema, choppiness, volume\_ratio | ai | 0.817 | -327.085 | 10.43% | 26 | DD stop | 0.647 | 2392 | 46.89% | 0.815 | 0.817 | 1.077 | 0.177 |
| [G16 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_f198ab0d73a894041a78.json) | channel\_breakout\_12 | bounded\_fallback | 0.667 | -564.993 | 10.13% | 27 | DD stop | 0.587 | 941 | 23.45% | 0.724 | 0.667 | 0.357 | 0.141 |
| [G16 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_b4551d3173ddb20e1512.json) | expression\_v1 — ema, ema, choppiness, volume\_ratio, donchian\_high, donchian\_low | ai | 0.000 | -634.248 | 10.57% | 7 | DD stop | 0.000 | 9 | 0.90% | 0.000 | 0.000 | 0.000 | n/a |
| [G16 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_87332291ae3c5277b3a3.json) | channel\_breakout\_6 | bounded\_fallback | 0.392 | -654.746 | 10.91% | 15 | DD stop | 0.582 | 548 | 14.89% | 0.381 | 0.392 | 0.173 | 0.381 |
| [G16 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_6984ffeba12c981fd166.json) | channel\_breakout\_12 | bounded\_fallback | 0.407 | -379.276 | 10.42% | 8 | DD stop | 0.608 | 532 | 13.58% | 0.339 | 0.407 | 0.724 | 0.000 |
| [G16 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_8d96d0904d6fc643aa74.json) | channel\_breakout\_6 | bounded\_fallback | 0.159 | -624.427 | 10.44% | 8 | DD stop | 0.674 | 1122 | 21.39% | 0.154 | 0.159 | 0.365 | 0.149 |
| [G16 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_6d9127a6cfe6702eef46.json) | expression\_v1 — ema, sma, structure\_break\_up | ai | 0.755 | -272.512 | 10.57% | 16 | DD stop | 0.711 | 4436 | 59.94% | 1.049 | 0.755 | 0.563 | 0.827 |
| [G16 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_78df6a3d588ede7995a7.json) | channel\_breakout\_12 | bounded\_fallback | 0.147 | -688.716 | 11.52% | 9 | DD stop | 0.633 | 818 | 18.30% | 0.156 | 0.147 | 0.794 | 0.147 |
| [G16 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_016/experiment_28c1ef509140b46e0319.json) | channel\_breakout\_6 | bounded\_fallback | 0.121 | -639.880 | 10.66% | 8 | DD stop | 0.644 | 1257 | 25.96% | 0.123 | 0.121 | 0.507 | 0.337 |

#### Generasi 15 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G15 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_66237fd04df44ddcf365.json) | channel\_breakout\_6 | bounded\_fallback | 0.127 | -606.765 | 10.11% | 8 | DD stop | 0.636 | 1521 | 30.76% | 0.113 | 0.127 | 0.480 | 0.247 |
| [G15 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_38c66f1f239f4a8f61a4.json) | expression\_v1 — ema, choppiness, volume\_ratio | ai | 0.815 | -159.105 | 10.01% | 12 | DD stop | 0.685 | 2741 | 46.24% | 0.890 | 0.815 | 0.676 | 1.036 |
| [G15 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_32a88e629f337e935da0.json) | trend\_impulse | bounded\_fallback | 0.389 | -393.299 | 10.30% | 8 | DD stop | 0.618 | 1054 | 24.18% | 0.339 | 0.389 | 0.736 | 0.252 |
| [G15 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_e22f4a9c2ddae68288aa.json) | channel\_breakout\_12 | bounded\_fallback | 0.688 | -477.763 | 10.40% | 23 | DD stop | 0.581 | 767 | 20.30% | 0.654 | 0.688 | 0.343 | 0.144 |
| [G15 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_9235fd367bbb675a893e.json) | trend\_retest | bounded\_fallback | 0.000 | -674.835 | 11.25% | 7 | DD stop | 0.618 | 961 | 21.81% | 0.000 | 0.000 | 0.644 | 0.572 |
| [G15 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_861787e8e693c9ffdbfa.json) | channel\_breakout\_6 | bounded\_fallback | 0.127 | -603.643 | 10.06% | 8 | DD stop | 0.660 | 1311 | 25.48% | 0.115 | 0.127 | 0.508 | 0.338 |
| [G15 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_2c48073719a32b4b214a.json) | channel\_breakout\_12 | bounded\_fallback | 0.139 | -672.754 | 11.21% | 9 | DD stop | 0.630 | 1327 | 28.45% | 0.132 | 0.139 | 0.431 | 0.244 |
| [G15 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_25147a4609aa374caa6f.json) | channel\_breakout\_12 | bounded\_fallback | 0.239 | -666.256 | 11.10% | 11 | DD stop | 0.581 | 431 | 11.91% | 0.245 | 0.239 | 0.686 | 0.743 |
| [G15 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_2488055c60a215ebb2df.json) | expression\_v1 — ema, ema, choppiness, volume\_ratio | ai | 0.815 | -159.105 | 10.01% | 12 | DD stop | 0.685 | 2741 | 46.24% | 0.890 | 0.815 | 0.676 | 1.036 |
| [G15 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_06266c553eb4c92b0d33.json) | expression\_v1 — ema, choppiness, volume\_ratio | ai | 0.817 | -327.085 | 10.43% | 26 | DD stop | 0.647 | 2392 | 46.89% | 0.815 | 0.817 | 1.077 | 0.177 |
| [G15 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_9fefcef3bedf274fcaa4.json) | channel\_breakout\_6 | bounded\_fallback | 0.379 | -425.771 | 11.20% | 9 | DD stop | 0.609 | 751 | 18.41% | 0.147 | 0.379 | 0.276 | 0.134 |
| [G15 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_015/experiment_8d516f001697664fb810.json) | expression\_v1 — ema, sma, choppiness | ai | 0.815 | -159.105 | 10.01% | 12 | DD stop | 0.685 | 2741 | 46.24% | 0.890 | 0.815 | 0.676 | 1.036 |

#### Generasi 14 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G14 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_679bf6cd6a819a78c07e.json) | trend\_retest | bounded\_fallback | 0.387 | -601.307 | 10.02% | 13 | DD stop | 0.530 | 347 | 11.07% | 0.306 | 0.387 | 0.456 | 0.525 |
| [G14 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_c790a52a88a59d5a296e.json) | channel\_breakout\_12 | bounded\_fallback | 0.141 | -660.644 | 11.01% | 9 | DD stop | 0.625 | 1079 | 24.04% | 0.144 | 0.141 | 0.360 | 0.253 |
| [G14 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_9073734556dc0210e9c7.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -612.435 | 10.21% | 6 | DD stop | 0.613 | 656 | 16.03% | 0.000 | 0.000 | 0.739 | 0.138 |
| [G14 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_4250ad7e5380e047932e.json) | trend\_retest | bounded\_fallback | 0.264 | -637.761 | 10.63% | 11 | DD stop | 0.484 | 294 | 10.60% | 0.250 | 0.264 | 0.379 | 0.496 |
| [G14 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_d7c8d20656d91dd3b9e8.json) | channel\_breakout\_6 | bounded\_fallback | 0.129 | -594.701 | 11.21% | 8 | DD stop | 0.626 | 1235 | 27.19% | 0.126 | 0.129 | 0.524 | 0.143 |
| [G14 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_2b134b6c07f0e87c1b63.json) | channel\_breakout\_12 | bounded\_fallback | 0.593 | -580.554 | 10.09% | 22 | DD stop | 0.641 | 585 | 13.53% | 0.469 | 0.593 | 0.734 | 0.000 |
| [G14 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_ef37a3ae4165fd52897b.json) | trend\_impulse | bounded\_fallback | 0.298 | -591.898 | 10.17% | 10 | DD stop | 0.626 | 1209 | 26.57% | 0.297 | 0.298 | 0.659 | 0.352 |
| [G14 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_6d42d2c0c339596dc46a.json) | channel\_breakout\_6 | bounded\_fallback | 0.190 | -503.434 | 10.16% | 7 | DD stop | 0.658 | 985 | 20.22% | 0.171 | 0.190 | 0.551 | 0.247 |
| [G14 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_80a2fc6687c42a0bced2.json) | expression\_v1 — formula, formula, formula, formula, choppiness | bounded\_fallback | 0.182 | -601.541 | 10.03% | 8 | DD stop | 0.487 | 2700 | 61.30% | 0.132 | 0.182 | 0.165 | 0.657 |
| [G14 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_91f8668c4b5aea9a9b65.json) | expression\_v1 — ema, atr, formula, formula, formula, efficiency\_ratio | bounded\_fallback | 0.512 | -412.966 | 11.31% | 13 | DD stop | 0.680 | 729 | 16.51% | 0.277 | 0.512 | 0.387 | 0.856 |
| [G14 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_fdbd60dd8671c06e7f8d.json) | expression\_v1 — ema, ema, formula, ema | bounded\_fallback | 0.422 | -533.064 | 10.13% | 11 | DD stop | 0.653 | 1362 | 29.47% | 0.402 | 0.422 | 0.261 | 0.662 |
| [G14 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_014/experiment_a31a324dfa5a20aee722.json) | expression\_v1 — ema, ema, choppiness | ai | 0.815 | -159.105 | 10.01% | 12 | DD stop | 0.685 | 2741 | 46.24% | 0.890 | 0.815 | 0.676 | 1.036 |

#### Generasi 13 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G13 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_53151f715217bd94fad5.json) | channel\_breakout\_6 | bounded\_fallback | 0.406 | -651.002 | 10.85% | 15 | DD stop | 0.593 | 610 | 15.65% | 0.394 | 0.406 | 0.642 | 0.258 |
| [G13 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_c0e38746d9991a37c991.json) | trend\_impulse | bounded\_fallback | 0.774 | -320.617 | 11.24% | 22 | DD stop | 0.651 | 673 | 14.91% | 0.751 | 0.774 | 0.702 | 0.154 |
| [G13 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_9967bdad9d74865f609e.json) | trend\_retest | bounded\_fallback | 0.000 | -629.242 | 10.49% | 7 | DD stop | 0.567 | 904 | 24.11% | 0.000 | 0.000 | 0.639 | 0.633 |
| [G13 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_a0ca3a1de87d0d4861e6.json) | trend\_impulse | bounded\_fallback | 0.298 | -591.898 | 10.17% | 10 | DD stop | 0.653 | 751 | 16.23% | 0.297 | 0.298 | 0.721 | 0.278 |
| [G13 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_82e7b59e44d75a2f9f13.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -605.911 | 10.10% | 6 | DD stop | 0.640 | 806 | 17.71% | 0.000 | 0.000 | 0.362 | 0.373 |
| [G13 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_292dee7807f6c200f056.json) | trend\_impulse | bounded\_fallback | 0.178 | -611.528 | 10.19% | 8 | DD stop | 0.610 | 980 | 23.49% | 0.164 | 0.178 | 0.460 | 0.418 |
| [G13 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_000670a911e08407db86.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -602.619 | 10.04% | 6 | DD stop | 0.572 | 410 | 11.71% | 0.000 | 0.000 | 0.518 | 0.000 |
| [G13 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_039b5544c44f9a450b40.json) | channel\_breakout\_12 | bounded\_fallback | 0.606 | -618.255 | 10.30% | 25 | DD stop | 0.618 | 576 | 14.14% | 0.563 | 0.606 | 0.663 | 0.508 |
| [G13 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_257d39b774e54a8c9826.json) | trend\_retest | bounded\_fallback | 0.187 | -681.169 | 11.35% | 10 | DD stop | 0.554 | 225 | 7.25% | 0.110 | 0.187 | 0.685 | 0.741 |
| [G13 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_1606779e634cf7c96349.json) | trend\_retest | bounded\_fallback | 0.000 | -673.856 | 11.23% | 7 | DD stop | 0.611 | 538 | 13.39% | 0.000 | 0.000 | 0.588 | 0.813 |
| [G13 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_6b1df5c706191cdede6e.json) | expression\_v1 — sma, atr | ai | 1.171 | 241.486 | 10.53% | 22 | DD stop | 0.692 | 3516 | 54.22% | 1.233 | 1.171 | 0.534 | 0.416 |
| [G13 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_013/experiment_fac0ddcad8fb68df82da.json) | trend\_retest | bounded\_fallback | 0.294 | -674.101 | 11.24% | 12 | DD stop | 0.583 | 281 | 8.26% | 0.257 | 0.294 | 0.379 | 0.717 |

#### Generasi 12 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G12 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_4a43a2287285dde3b826.json) | trend\_retest | bounded\_fallback | 0.412 | -623.917 | 10.40% | 14 | DD stop | 0.614 | 357 | 9.11% | 0.312 | 0.412 | 0.302 | 0.767 |
| [G12 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_9d961a48a759c9c1fac7.json) | trend\_retest | bounded\_fallback | 0.000 | -655.074 | 10.92% | 7 | DD stop | 0.494 | 188 | 7.09% | 0.000 | 0.000 | 0.288 | 0.412 |
| [G12 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_565ade00688118f0753d.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -611.527 | 10.19% | 6 | DD stop | 0.607 | 770 | 18.67% | 0.000 | 0.000 | 0.349 | 0.373 |
| [G12 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_23644f97375abadc2d12.json) | expression\_v1 — donchian\_high, donchian\_low, ema, ema, volume\_ratio | ai | 0.000 | -679.414 | 11.32% | 7 | DD stop | 0.489 | 41 | 1.83% | 0.000 | 0.000 | 0.567 | n/a |
| [G12 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_4595434d9e9a283df1ed.json) | expression\_v1 — donchian\_high, donchian\_low, ema, ema, volume\_ratio | ai | 0.000 | -617.976 | 10.30% | 7 | DD stop | 0.484 | 41 | 1.86% | 0.000 | 0.000 | 0.678 | 0.000 |
| [G12 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_afaf7beb6581b79b09c7.json) | expression\_v1 — donchian\_high, donchian\_low, ema, ema, volume\_ratio | ai | 0.248 | -530.412 | 10.23% | 9 | DD stop | 0.689 | 49 | 1.86% | 0.237 | 0.248 | 0.853 | 0.000 |
| [G12 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_56f4837c45fd351c3edc.json) | expression\_v1 — zscore, choppiness, efficiency\_ratio | bounded\_fallback | 0.479 | -679.151 | 11.32% | 19 | DD stop | 0.568 | 1417 | 33.37% | 0.439 | 0.479 | 0.518 | 0.264 |
| [G12 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_4b1f84b8bf3cb83dffe2.json) | expression\_v1 — fvg\_bull\_retest, fvg\_bear\_retest, ema | bounded\_fallback | 0.331 | -382.779 | 10.93% | 7 | DD stop | 0.680 | 3629 | 56.34% | 0.215 | 0.331 | 0.231 | 0.199 |
| [G12 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_f59a7636dfead2c27fbf.json) | expression\_v1 — sweep\_bull\_reversal, sweep\_bear\_reversal, choppiness | bounded\_fallback | 0.920 | -221.869 | 10.54% | 52 | DD stop | 0.712 | 3836 | 51.90% | 0.863 | 0.920 | 0.446 | 0.886 |
| [G12 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_b3e463b81df5dacd1207.json) | trend\_retest | bounded\_fallback | 0.362 | -605.908 | 10.10% | 13 | DD stop | 0.548 | 431 | 12.86% | 0.328 | 0.362 | 0.358 | 0.669 |
| [G12 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_0541ac98d3b2c6b6a9ae.json) | trend\_retest | bounded\_fallback | 0.000 | -622.094 | 10.37% | 7 | DD stop | 0.586 | 475 | 12.76% | 0.000 | 0.000 | 0.497 | 0.665 |
| [G12 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_012/experiment_82e9a05fec0da52b5d58.json) | trend\_impulse | bounded\_fallback | 0.309 | -594.882 | 10.18% | 10 | DD stop | 0.655 | 1042 | 21.35% | 0.168 | 0.309 | 0.537 | 0.251 |

#### Generasi 11 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G11 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_a2930fa58dbac0f50541.json) | channel\_breakout\_12 | bounded\_fallback | 0.831 | -237.428 | 10.95% | 23 | DD stop | 0.562 | 914 | 25.04% | 0.765 | 0.831 | 0.320 | 0.136 |
| [G11 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_6afcee57fbc24bc21116.json) | channel\_breakout\_12 | bounded\_fallback | 0.147 | -688.716 | 11.52% | 9 | DD stop | 0.615 | 723 | 17.31% | 0.156 | 0.147 | 0.794 | 0.146 |
| [G11 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_dc668748512963f679b1.json) | trend\_retest | bounded\_fallback | 0.185 | -647.961 | 10.80% | 9 | DD stop | 0.619 | 786 | 18.57% | 0.187 | 0.185 | 0.317 | 0.571 |
| [G11 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_b57d1af752c346cae9cf.json) | trend\_retest | bounded\_fallback | 0.417 | -611.368 | 10.92% | 14 | DD stop | 0.655 | 315 | 7.50% | 0.312 | 0.417 | 0.452 | 0.836 |
| [G11 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_2cad851047ffc95932d6.json) | expression\_v1 — donchian\_high, donchian\_low, ema, ema, volume\_ratio | ai | 0.000 | -606.482 | 10.11% | 7 | DD stop | 0.335 | 24 | 1.39% | 0.000 | 0.000 | 0.806 | 0.000 |
| [G11 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_48600eb68ea8a6c6cc02.json) | expression\_v1 — donchian\_high, donchian\_low, ema, ema, volume\_ratio | ai | 1.428 | 375.955 | 10.79% | 14 | DD stop | 0.950 | 28 | 1.42% | 1.412 | 1.564 | 0.666 | 0.000 |
| [G11 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_d5bc0d2afb525c49a82a.json) | expression\_v1 — donchian\_high, donchian\_low, ema, ema, volume\_ratio | ai | 0.431 | -531.018 | 10.75% | 12 | DD stop | 0.370 | 30 | 1.92% | 0.423 | 0.431 | 0.000 | 0.000 |
| [G11 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_da2191a7fe815442fd50.json) | trend\_retest | bounded\_fallback | 0.112 | -620.971 | 10.35% | 8 | DD stop | 0.565 | 239 | 7.43% | 0.108 | 0.112 | 0.380 | 0.487 |
| [G11 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_000332a2fdf3550a5e48.json) | trend\_retest | bounded\_fallback | 0.409 | -630.205 | 10.50% | 15 | DD stop | 0.615 | 347 | 8.91% | 0.319 | 0.409 | 0.000 | 0.686 |
| [G11 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_62652fda7ad9e64f182a.json) | channel\_breakout\_6 | bounded\_fallback | 0.121 | -641.423 | 10.69% | 8 | DD stop | 0.638 | 1564 | 31.53% | 0.115 | 0.121 | 0.469 | 0.320 |
| [G11 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_e0fd731333ec91642907.json) | channel\_breakout\_12 | bounded\_fallback | 0.389 | -479.737 | 10.28% | 11 | DD stop | 0.573 | 435 | 12.37% | 0.427 | 0.389 | 0.651 | 0.000 |
| [G11 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_011/experiment_150674113cebace74248.json) | trend\_impulse | bounded\_fallback | 0.520 | -588.688 | 10.11% | 17 | DD stop | 0.622 | 532 | 13.02% | 0.311 | 0.520 | 0.752 | 0.138 |

#### Generasi 10 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G10 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_6ad789e89a171ee56b9d.json) | expression\_v1 — sma, atr | bounded\_fallback | 1.031 | 42.921 | 10.03% | 22 | DD stop | 0.571 | 3130 | 59.62% | 0.933 | 1.031 | 0.253 | 0.535 |
| [G10 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_d3ce6aa5d850bf0259b0.json) | expression\_v1 — donchian\_high, donchian\_low, ema | bounded\_fallback | 0.295 | -632.068 | 10.53% | 11 | DD stop | 0.763 | 1843 | 28.11% | 0.000 | 0.295 | 0.471 | 0.219 |
| [G10 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_a60acf1404403e86da71.json) | expression\_v1 — roc, ema | bounded\_fallback | 0.497 | -370.426 | 10.62% | 9 | DD stop | 0.505 | 4181 | 77.84% | 0.168 | 0.497 | 0.787 | 0.488 |
| [G10 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_8e36f5efcdf97295afce.json) | expression\_v1 — bollinger\_upper, bollinger\_lower, zscore | bounded\_fallback | 0.611 | -636.214 | 10.74% | 27 | DD stop | 0.646 | 3285 | 52.00% | 0.612 | 0.611 | 0.291 | 0.543 |
| [G10 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_f755278f6f9d54a07806.json) | expression\_v1 — volume\_ratio, rsi, ema | bounded\_fallback | 0.705 | -273.709 | 10.89% | 14 | DD stop | 0.732 | 1309 | 23.00% | 0.730 | 0.705 | 0.632 | 0.760 |
| [G10 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_ed739139d9fac10330ff.json) | channel\_breakout\_6 | bounded\_fallback | 0.410 | -640.153 | 10.67% | 15 | DD stop | 0.631 | 691 | 15.66% | 0.408 | 0.410 | 0.642 | 0.365 |
| [G10 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_14eff181f609b61e11b2.json) | trend\_retest | bounded\_fallback | 0.000 | -633.026 | 10.55% | 7 | DD stop | 0.569 | 1069 | 27.72% | 0.000 | 0.000 | 0.492 | 0.416 |
| [G10 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_dfd44b08b7ec53121ebd.json) | trend\_retest | bounded\_fallback | 0.477 | -603.106 | 10.05% | 16 | DD stop | 0.612 | 454 | 11.47% | 0.374 | 0.477 | 0.579 | 0.870 |
| [G10 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_675e430370e81cc8baf4.json) | trend\_impulse | bounded\_fallback | 0.182 | -593.888 | 10.16% | 8 | DD stop | 0.702 | 518 | 9.87% | 0.186 | 0.182 | 0.555 | 0.000 |
| [G10 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_b806abd2fcadd2278436.json) | channel\_breakout\_12 | bounded\_fallback | 0.144 | -648.672 | 10.81% | 9 | DD stop | 0.615 | 1252 | 27.86% | 0.146 | 0.144 | 0.346 | 0.261 |
| [G10 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_f995ce2b1edcd88eb6a4.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -611.524 | 10.19% | 6 | DD stop | 0.594 | 579 | 15.09% | 0.000 | 0.000 | 0.178 | 0.143 |
| [G10 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_010/experiment_52ed251735a985c4d034.json) | trend\_retest | bounded\_fallback | 0.000 | -624.560 | 10.41% | 7 | DD stop | 0.591 | 1302 | 30.48% | 0.000 | 0.000 | 0.485 | 0.417 |

#### Generasi 9 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G9 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_0b6c79f8e6ed8661e81c.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -619.926 | 10.33% | 7 | DD stop | 0.596 | 315 | 8.64% | 0.000 | 0.000 | 0.651 | 0.559 |
| [G9 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_1f1befb1b257dc33f4f5.json) | trend\_retest | bounded\_fallback | 0.156 | -638.766 | 10.65% | 9 | DD stop | 0.624 | 681 | 16.48% | 0.332 | 0.156 | 0.567 | 0.552 |
| [G9 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_35c0631f74fb2f11aef1.json) | trend\_impulse | bounded\_fallback | 0.463 | -584.501 | 10.04% | 15 | DD stop | 0.676 | 570 | 11.80% | 0.284 | 0.463 | 0.655 | 0.000 |
| [G9 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_b3b2ff5f86b187c44075.json) | trend\_retest | bounded\_fallback | 0.156 | -638.766 | 10.65% | 9 | DD stop | 0.617 | 737 | 17.93% | 0.332 | 0.156 | 0.317 | 0.621 |
| [G9 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_323caa2243767420add9.json) | trend\_impulse | bounded\_fallback | 0.455 | -602.647 | 10.35% | 15 | DD stop | 0.684 | 578 | 11.67% | 0.311 | 0.455 | 0.655 | 0.000 |
| [G9 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_ecc73c468e6fa77de82a.json) | trend\_retest | bounded\_fallback | 0.146 | -689.779 | 11.50% | 9 | DD stop | 0.627 | 720 | 16.81% | 0.152 | 0.146 | 0.567 | 0.505 |
| [G9 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_1b07b88b4b253f8fae87.json) | trend\_retest | bounded\_fallback | 0.312 | -675.377 | 11.26% | 13 | DD stop | 0.541 | 338 | 10.53% | 0.313 | 0.312 | 0.519 | 0.816 |
| [G9 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_e70a9eecfea6533190ad.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -636.099 | 10.60% | 7 | DD stop | 0.636 | 396 | 9.49% | 0.000 | 0.000 | 0.643 | 0.272 |
| [G9 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_18a2548f055ff8bb6e98.json) | channel\_breakout\_6 | bounded\_fallback | 0.160 | -569.649 | 10.21% | 8 | DD stop | 0.692 | 1288 | 22.65% | 0.310 | 0.160 | 0.542 | 0.154 |
| [G9 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_2278837b79fe180ed3ff.json) | channel\_breakout\_6 | bounded\_fallback | 0.257 | -605.601 | 10.09% | 10 | DD stop | 0.582 | 505 | 13.64% | 0.228 | 0.257 | 0.587 | 0.400 |
| [G9 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_de0346299a072c7aac58.json) | channel\_breakout\_6 | bounded\_fallback | 0.508 | -425.008 | 10.06% | 13 | DD stop | 0.635 | 1152 | 24.64% | 0.400 | 0.508 | 0.454 | 0.239 |
| [G9 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_009/experiment_1c3c32d311e2d5386707.json) | trend\_retest | bounded\_fallback | 0.000 | -623.461 | 10.39% | 6 | DD stop | 0.606 | 573 | 14.28% | 0.000 | 0.000 | 0.589 | 0.772 |

#### Generasi 8 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G8 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_cd3edede9411b2f89265.json) | trend\_retest | bounded\_fallback | 0.000 | -629.242 | 10.49% | 7 | DD stop | 0.574 | 936 | 24.43% | 0.000 | 0.000 | 0.639 | 0.633 |
| [G8 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_d78a5d3d09f8051e1af8.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -677.309 | 11.29% | 7 | DD stop | 0.589 | 629 | 16.56% | 0.127 | 0.000 | 0.325 | 0.328 |
| [G8 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_32d302f6eadb79251bc5.json) | trend\_retest | bounded\_fallback | 0.294 | -674.101 | 11.24% | 12 | DD stop | 0.535 | 280 | 9.00% | 0.257 | 0.294 | 0.000 | 0.715 |
| [G8 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_cde2ef26db65c0a630df.json) | trend\_impulse | bounded\_fallback | 0.180 | -605.165 | 10.09% | 8 | DD stop | 0.631 | 624 | 14.86% | 0.159 | 0.180 | 0.510 | 0.307 |
| [G8 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_fa454263e44cf7951f41.json) | trend\_retest | bounded\_fallback | 0.388 | -600.652 | 10.01% | 13 | DD stop | 0.500 | 342 | 11.76% | 0.312 | 0.388 | 0.588 | 0.608 |
| [G8 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_1f012707fd7446d1ee30.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -615.529 | 10.26% | 6 | DD stop | 0.600 | 478 | 12.48% | 0.000 | 0.000 | 0.619 | 0.353 |
| [G8 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_af6b6a50dcf8d612d208.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -615.793 | 10.26% | 6 | DD stop | 0.634 | 393 | 9.47% | 0.146 | 0.000 | 0.763 | 0.000 |
| [G8 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_a310a8b8d125f06573de.json) | trend\_impulse | bounded\_fallback | 0.291 | -653.629 | 11.16% | 11 | DD stop | 0.670 | 388 | 8.36% | 0.301 | 0.291 | 0.479 | 0.662 |
| [G8 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_4d2a6f3a52cf0a208d9e.json) | channel\_breakout\_6 | bounded\_fallback | 0.126 | -612.422 | 10.21% | 8 | DD stop | 0.673 | 1672 | 30.07% | 0.119 | 0.126 | 0.467 | 0.142 |
| [G8 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_3dc8ad4300933c916034.json) | trend\_impulse | bounded\_fallback | 0.286 | -668.644 | 11.41% | 11 | DD stop | 0.644 | 445 | 10.34% | 0.295 | 0.286 | 0.578 | 0.353 |
| [G8 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_51b48f6e607cb6a9e7df.json) | trend\_impulse | bounded\_fallback | 0.300 | -586.066 | 10.07% | 10 | DD stop | 0.681 | 742 | 14.78% | 0.632 | 0.300 | 0.739 | 0.153 |
| [G8 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_008/experiment_4eca1622bb2fd217f52e.json) | trend\_impulse | bounded\_fallback | 0.340 | -520.746 | 10.65% | 10 | DD stop | 0.633 | 309 | 7.74% | 0.325 | 0.340 | 0.410 | 0.507 |

#### Generasi 7 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G7 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_b73d90c75734e77b2f1b.json) | channel\_breakout\_6 | bounded\_fallback | 0.143 | -528.330 | 10.12% | 7 | DD stop | 0.648 | 1504 | 30.24% | 0.141 | 0.143 | 0.569 | 0.253 |
| [G7 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_3b612d419969a0f8b42f.json) | trend\_impulse | bounded\_fallback | 0.587 | -449.073 | 11.20% | 16 | DD stop | 0.609 | 466 | 12.20% | 0.369 | 0.587 | 0.580 | 0.000 |
| [G7 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_6552308a66cb528b4c23.json) | channel\_breakout\_12 | bounded\_fallback | 0.193 | -493.985 | 10.01% | 7 | DD stop | 0.656 | 818 | 17.71% | 0.332 | 0.193 | 0.777 | 0.133 |
| [G7 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_014d53e09b54c1de0bd8.json) | trend\_impulse | bounded\_fallback | 0.178 | -610.640 | 10.18% | 8 | DD stop | 0.632 | 617 | 14.66% | 0.444 | 0.178 | 0.510 | 0.307 |
| [G7 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_dfea2d86fd0ae0bfdd3a.json) | channel\_breakout\_12 | bounded\_fallback | 0.141 | -660.644 | 11.01% | 9 | DD stop | 0.613 | 995 | 23.20% | 0.144 | 0.141 | 0.360 | 0.284 |
| [G7 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_24e9ef724a5fd824c0f8.json) | channel\_breakout\_6 | bounded\_fallback | 0.407 | -377.984 | 10.40% | 8 | DD stop | 0.579 | 658 | 17.79% | 0.415 | 0.407 | 0.276 | 0.133 |
| [G7 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_71a8ced060c3b06c5fa9.json) | trend\_retest | bounded\_fallback | 0.294 | -674.101 | 11.24% | 12 | DD stop | 0.539 | 289 | 9.16% | 0.257 | 0.294 | 0.302 | 0.569 |
| [G7 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_db89aa1ec32ebaf5f8c7.json) | channel\_breakout\_12 | bounded\_fallback | 0.454 | -598.144 | 10.77% | 15 | DD stop | 0.593 | 530 | 13.95% | 0.417 | 0.454 | 0.741 | 0.142 |
| [G7 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_cbeae23611006096f3e9.json) | trend\_retest | bounded\_fallback | 0.000 | -655.074 | 10.92% | 7 | DD stop | 0.506 | 196 | 7.04% | 0.000 | 0.000 | 0.524 | 0.384 |
| [G7 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_8581312ffc260e81f0d2.json) | channel\_breakout\_6 | bounded\_fallback | 0.151 | -666.997 | 11.15% | 9 | DD stop | 0.649 | 938 | 19.64% | 0.161 | 0.151 | 0.420 | 0.356 |
| [G7 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_df153b7242696f57d891.json) | channel\_breakout\_12 | bounded\_fallback | 0.759 | -397.225 | 10.19% | 27 | DD stop | 0.615 | 996 | 23.36% | 0.735 | 0.759 | 0.316 | 0.137 |
| [G7 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_007/experiment_d009865e5a6ba5f8db23.json) | channel\_breakout\_6 | bounded\_fallback | 0.129 | -592.620 | 11.18% | 8 | DD stop | 0.590 | 1343 | 31.86% | 0.126 | 0.129 | 0.585 | 0.253 |

#### Generasi 6 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G6 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_e738aed34c85d467fcf1.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.763 | -204.001 | 10.18% | 13 | DD stop | 0.503 | 284 | 10.28% | 0.605 | 0.763 | 0.524 | 0.521 |
| [G6 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_2807bdae6b90aca72b56.json) | trend\_impulse | bounded\_fallback | 0.596 | -551.755 | 11.58% | 19 | DD stop | 0.707 | 692 | 12.77% | 0.580 | 0.596 | 0.789 | 0.153 |
| [G6 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_b2f77a9db55a1994690e.json) | channel\_breakout\_6 | bounded\_fallback | 0.149 | -676.722 | 11.32% | 9 | DD stop | 0.635 | 756 | 17.11% | 0.158 | 0.149 | 0.245 | 0.000 |
| [G6 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_9fb8053b8e27b2417c41.json) | channel\_breakout\_12 | bounded\_fallback | 0.144 | -648.672 | 10.81% | 9 | DD stop | 0.612 | 1271 | 28.52% | 0.146 | 0.144 | 0.374 | 0.261 |
| [G6 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_8ae598605b2560eed544.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.359 | -539.653 | 11.40% | 10 | DD stop | 0.319 | 21 | 1.29% | 0.285 | 0.359 | 0.240 | 0.000 |
| [G6 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_39dded53ad564e9b84bf.json) | trend\_impulse | bounded\_fallback | 0.466 | -440.731 | 11.51% | 11 | DD stop | 0.638 | 1186 | 25.01% | 0.290 | 0.466 | 0.656 | 0.252 |
| [G6 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_2a9dd2f7acd75eb21e6a.json) | trend\_retest | bounded\_fallback | 0.000 | -604.486 | 10.07% | 6 | DD stop | 0.522 | 443 | 14.14% | 0.369 | 0.000 | 0.391 | 0.622 |
| [G6 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_7e882e7bc4e15eda2b75.json) | trend\_retest | bounded\_fallback | 0.000 | -633.026 | 10.55% | 7 | DD stop | 0.567 | 1121 | 28.94% | 0.000 | 0.000 | 0.492 | 0.416 |
| [G6 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_0e9ab2f97fe53d32efcb.json) | channel\_breakout\_6 | bounded\_fallback | 0.000 | -608.078 | 10.13% | 6 | DD stop | 0.597 | 662 | 16.92% | 0.000 | 0.000 | 0.178 | 0.141 |
| [G6 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_06aebcf01564ccefbceb.json) | trend\_impulse | bounded\_fallback | 0.521 | -586.562 | 10.08% | 17 | DD stop | 0.612 | 525 | 13.24% | 0.458 | 0.521 | 0.752 | 0.138 |
| [G6 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_0fde6dd4af926df153e7.json) | trend\_impulse | bounded\_fallback | 0.429 | -353.276 | 10.02% | 8 | DD stop | 0.654 | 1089 | 22.11% | 0.174 | 0.429 | 0.403 | 0.252 |
| [G6 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_006/experiment_d35bfe25282234f3a6cf.json) | channel\_breakout\_6 | bounded\_fallback | 0.172 | -567.724 | 11.21% | 8 | DD stop | 0.638 | 890 | 19.64% | 0.173 | 0.172 | 0.403 | 0.147 |

#### Generasi 5 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G5 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_9e0d48930b41def2c298.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.573 | -281.387 | 10.33% | 9 | DD stop | n/a | n/a | n/a | 0.291 | 0.573 | 0.176 | 0.529 |
| [G5 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_3c7a20271b1ed02c1f5a.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.795 | -138.053 | 10.30% | 10 | DD stop | n/a | n/a | n/a | 0.423 | 0.795 | 0.354 | 0.480 |
| [G5 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_dd2c5a8b01df5369ee4f.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.747 | -329.741 | 10.82% | 20 | DD stop | n/a | n/a | n/a | 0.619 | 0.747 | 0.222 | 0.686 |
| [G5 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_97fa9e910d32b8d4dd28.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.548 | -643.818 | 10.73% | 21 | DD stop | n/a | n/a | n/a | 0.365 | 0.365 | 1.052 | 0.000 |
| [G5 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_806e416c75637313d9d7.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.193 | -633.635 | 10.56% | 9 | DD stop | n/a | n/a | n/a | 0.105 | 0.000 | 0.787 | 0.000 |
| [G5 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_e14b48a161dcb028921b.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.314 | -635.915 | 10.60% | 12 | DD stop | n/a | n/a | n/a | 0.280 | 0.276 | 0.390 | 0.000 |
| [G5 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_e668678e70692e5e23d1.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.947 | -72.881 | 10.63% | 22 | DD stop | n/a | n/a | n/a | 0.686 | 0.947 | 0.219 | 0.701 |
| [G5 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_1f663c6769f1e590769b.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.223 | -430.985 | 10.42% | 7 | DD stop | n/a | n/a | n/a | 0.203 | 0.223 | 0.232 | 0.000 |
| [G5 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_d45cd80fbb5788d6daac.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.900 | -137.801 | 11.61% | 22 | DD stop | n/a | n/a | n/a | 0.653 | 0.900 | 0.219 | 0.655 |
| [G5 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_a47a328cf0c9f1ec7926.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.223 | -430.985 | 10.42% | 7 | DD stop | n/a | n/a | n/a | 0.203 | 0.223 | 0.232 | 0.000 |
| [G5 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_6fa88dccebd224a800b7.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.443 | -511.837 | 11.52% | 12 | DD stop | n/a | n/a | n/a | 0.357 | 0.443 | 0.490 | 0.515 |
| [G5 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_005/experiment_65b4ca2a5cc51b6ef887.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.422 | -444.371 | 10.83% | 10 | DD stop | 0.458 | 65 | 3.00% | 0.305 | 0.422 | 0.317 | 0.237 |

#### Generasi 4 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G4 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_840515774a34ca5c4cd5.json) | trend\_retest | ai | 0.154 | -644.631 | 10.74% | 9 | DD stop | n/a | n/a | n/a | n/a | 0.154 | 0.289 | 0.450 |
| [G4 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_6f1233cbc51d9b77dc56.json) | trend\_retest | bounded\_fallback | 0.000 | -608.819 | 10.15% | 6 | DD stop | n/a | n/a | n/a | n/a | 0.000 | 0.358 | 0.770 |
| [G4 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_b0698c48345a4b901f60.json) | trend\_retest | bounded\_fallback | 0.000 | -661.870 | 11.03% | 7 | DD stop | n/a | n/a | n/a | n/a | 0.000 | 0.542 | 0.581 |
| [G4 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_4207770f1200f7868183.json) | trend\_impulse | bounded\_fallback | 0.205 | -515.205 | 10.56% | 7 | DD stop | n/a | n/a | n/a | n/a | 0.205 | 0.484 | 0.270 |
| [G4 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_350f167de1c74cdddc86.json) | trend\_retest | bounded\_fallback | 0.112 | -620.971 | 10.35% | 8 | DD stop | n/a | n/a | n/a | n/a | 0.112 | 0.806 | 0.692 |
| [G4 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_67b71e000986b16650a3.json) | channel\_breakout\_6 | bounded\_fallback | 0.602 | -502.541 | 10.15% | 19 | DD stop | n/a | n/a | n/a | n/a | 0.602 | 0.276 | 0.000 |
| [G4 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_fb11e67b21b090515f48.json) | channel\_breakout\_12 | bounded\_fallback | 0.256 | -608.897 | 10.15% | 11 | DD stop | n/a | n/a | n/a | n/a | 0.256 | 0.628 | 0.609 |
| [G4 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_e625f9448707fb9aa945.json) | channel\_breakout\_12 | bounded\_fallback | 0.558 | -485.838 | 10.65% | 16 | DD stop | n/a | n/a | n/a | n/a | 0.558 | 0.726 | 0.143 |
| [G4 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_9d90e718ab5ea26d9fe4.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.193 | -631.268 | 10.52% | 9 | DD stop | n/a | n/a | n/a | n/a | 0.000 | 0.842 | 0.000 |
| [G4 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_ec09baf92704317643ee.json) | trend\_impulse | bounded\_fallback | 0.297 | -594.689 | 10.21% | 10 | DD stop | n/a | n/a | n/a | 0.293 | 0.297 | 0.555 | 0.352 |
| [G4 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_f1b3d703b00dbc732c25.json) | volatility\_squeeze\_breakout | bounded\_fallback | 0.953 | -64.936 | 10.51% | 22 | DD stop | n/a | n/a | n/a | 0.670 | 0.953 | 0.227 | 0.696 |
| [G4 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_004/experiment_f7dd94b70d18fc0770a8.json) | liquidity\_sweep\_reversal | bounded\_fallback | 0.352 | -681.991 | 11.37% | 14 | DD stop | n/a | n/a | n/a | 0.302 | 0.000 | 0.688 | 0.000 |

#### Generasi 3 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G3 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_bfbec40fad69fe519cee.json) | channel\_breakout\_12 | bounded\_fallback | 0.658 | -333.910 | 10.32% | 15 | DD stop | n/a | n/a | n/a | n/a | 0.658 | 0.791 | 0.666 |
| [G3 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_838e29a8141aa896f9ce.json) | channel\_breakout\_12 | bounded\_fallback | 0.558 | -671.633 | 11.60% | 23 | DD stop | n/a | n/a | n/a | n/a | 0.558 | 0.745 | 0.000 |
| [G3 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_74e4c6ef243fadb85214.json) | channel\_breakout\_12 | bounded\_fallback | 0.149 | -619.224 | 10.32% | 8 | DD stop | n/a | n/a | n/a | n/a | 0.149 | 0.360 | 0.256 |
| [G3 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_bf49c4470f5552bc7ba6.json) | trend\_impulse | bounded\_fallback | 0.594 | -436.943 | 11.00% | 16 | DD stop | n/a | n/a | n/a | n/a | 0.594 | 0.580 | 0.000 |
| [G3 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_e6e15d7b90285ec7ecd4.json) | trend\_impulse | bounded\_fallback | 0.476 | -598.037 | 10.23% | 15 | DD stop | n/a | n/a | n/a | n/a | 0.476 | 0.510 | 0.307 |
| [G3 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_05bd765d5446768468b0.json) | trend\_impulse | bounded\_fallback | 0.272 | -672.058 | 11.50% | 11 | DD stop | n/a | n/a | n/a | n/a | 0.272 | 0.735 | 0.153 |
| [G3 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_659daeefd4cd07bd3189.json) | channel\_breakout\_12 | bounded\_fallback | 0.139 | -672.754 | 11.21% | 9 | DD stop | n/a | n/a | n/a | n/a | 0.139 | 0.389 | 0.244 |
| [G3 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_e5933666ec15ecc77a28.json) | trend\_impulse | bounded\_fallback | 0.205 | -515.205 | 10.56% | 7 | DD stop | n/a | n/a | n/a | n/a | 0.205 | 0.484 | 0.363 |
| [G3 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_0aa3b058d2abe7a05795.json) | channel\_breakout\_12 | bounded\_fallback | 0.144 | -648.672 | 10.81% | 9 | DD stop | n/a | n/a | n/a | n/a | 0.144 | 0.389 | 0.261 |
| [G3 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_6f590bef4b6a6f9806da.json) | trend\_impulse | bounded\_fallback | 0.174 | -630.008 | 10.76% | 8 | DD stop | n/a | n/a | n/a | n/a | 0.174 | 0.460 | 0.417 |
| [G3 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_f4e62ea94e8519c72eae.json) | channel\_breakout\_12 | bounded\_fallback | 0.000 | -612.435 | 10.21% | 6 | DD stop | n/a | n/a | n/a | n/a | 0.000 | 0.710 | 0.284 |
| [G3 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_003/experiment_5b721e2fc3c7284f0526.json) | trend\_impulse | bounded\_fallback | 0.715 | -153.349 | 10.18% | 8 | DD stop | n/a | n/a | n/a | n/a | 0.715 | 0.744 | 0.252 |

#### Generasi 2 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G2 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_5927a107430b51af72d0.json) | trend\_retest | ai | 0.154 | -644.631 | 10.74% | 9 | DD stop | n/a | n/a | n/a | n/a | 0.154 | 0.289 | 0.450 |
| [G2 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_38adedc6cc5e19dfa08e.json) | trend\_retest | bounded\_fallback | 0.264 | -637.761 | 10.63% | 11 | DD stop | n/a | n/a | n/a | n/a | 0.264 | 0.452 | 0.496 |
| [G2 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_2033e4c6d02c3697bb1b.json) | trend\_retest | bounded\_fallback | 0.000 | -604.486 | 10.07% | 6 | DD stop | n/a | n/a | n/a | n/a | 0.000 | 0.423 | 0.606 |
| [G2 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_3098cb2238d2d5ad5f8a.json) | trend\_retest | bounded\_fallback | 0.000 | -624.560 | 10.41% | 7 | DD stop | n/a | n/a | n/a | n/a | 0.000 | 0.485 | 0.416 |
| [G2 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_a982ad77fad25ff64bbc.json) | channel\_breakout\_6 | bounded\_fallback | 0.688 | -362.397 | 10.22% | 18 | DD stop | n/a | n/a | n/a | n/a | 0.688 | 0.276 | 0.000 |
| [G2 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_b8434206fba25a338720.json) | channel\_breakout\_6 | bounded\_fallback | 0.138 | -505.121 | 10.29% | 7 | DD stop | n/a | n/a | n/a | n/a | 0.138 | 0.667 | 0.437 |
| [G2 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_833770d4689801c41c30.json) | channel\_breakout\_6 | bounded\_fallback | 0.151 | -666.997 | 11.15% | 9 | DD stop | n/a | n/a | n/a | n/a | 0.151 | 0.370 | 0.000 |
| [G2 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_4ac68f61bdd0a630e7de.json) | trend\_retest | bounded\_fallback | 0.000 | -674.102 | 11.24% | 7 | DD stop | n/a | n/a | n/a | n/a | 0.000 | 0.487 | 0.633 |
| [G2 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_62718c6cfd592540ae5b.json) | channel\_breakout\_6 | bounded\_fallback | 0.495 | -466.238 | 10.21% | 12 | DD stop | n/a | n/a | n/a | n/a | 0.495 | 0.473 | 0.251 |
| [G2 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_a8a90ae20cef369edd89.json) | trend\_retest | bounded\_fallback | 0.000 | -674.835 | 11.25% | 7 | DD stop | n/a | n/a | n/a | n/a | 0.000 | 0.487 | 0.567 |
| [G2 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_5da68d05141077f436c3.json) | channel\_breakout\_6 | bounded\_fallback | 0.263 | -457.316 | 10.07% | 7 | DD stop | n/a | n/a | n/a | n/a | 0.263 | 0.594 | 0.403 |
| [G2 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_campaigns/generation_002/experiment_dbe1f142da0469472d36.json) | trend\_retest | bounded\_fallback | 0.425 | -673.672 | 11.23% | 16 | DD stop | n/a | n/a | n/a | n/a | 0.425 | 0.358 | 0.777 |

#### Generasi 1 — 12/12

| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| [G1 #1](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_163ef37c312b3b3a33e6.json) | trend\_pullback | bounded\_fallback | 0.394 | -627.199 | 10.45% | 14 | DD stop | n/a | n/a | n/a | n/a | 0.394 | 0.360 | 0.556 |
| [G1 #2](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_7323df268f8e9912268f.json) | trend\_pullback | bounded\_fallback | 0.451 | -505.433 | 10.98% | 12 | DD stop | n/a | n/a | n/a | n/a | 0.451 | 0.669 | 0.470 |
| [G1 #3](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_c5b7196850e890cfe599.json) | trend\_pullback | bounded\_fallback | 0.459 | -625.544 | 10.43% | 16 | DD stop | n/a | n/a | n/a | n/a | 0.459 | 1.145 | 0.279 |
| [G1 #4](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_94a5624219ca26013418.json) | trend\_pullback | bounded\_fallback | 0.660 | -394.691 | 10.37% | 18 | DD stop | n/a | n/a | n/a | n/a | 0.660 | 0.655 | 0.556 |
| [G1 #5](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_a6aa9d0fa70b61fe8d2f.json) | trend\_breakout | bounded\_fallback | 0.737 | -192.823 | 11.00% | 11 | DD stop | n/a | n/a | n/a | n/a | 0.737 | 0.314 | 0.000 |
| [G1 #6](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_ede34571bc2400ea44b2.json) | trend\_breakout | bounded\_fallback | 0.483 | -667.770 | 11.39% | 18 | DD stop | n/a | n/a | n/a | n/a | 0.483 | 0.702 | 0.393 |
| [G1 #7](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_c4a8128b2936e322802c.json) | trend\_pullback | ai | 0.448 | -465.113 | 10.36% | 12 | DD stop | n/a | n/a | n/a | n/a | 0.448 | 0.689 | 0.556 |
| [G1 #8](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_76b2d77cf6d5bc4678c0.json) | trend\_breakout | bounded\_fallback | 0.273 | -667.504 | 11.16% | 11 | DD stop | n/a | n/a | n/a | n/a | 0.273 | 0.424 | 0.000 |
| [G1 #9](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_21beb1f3c863d2ee1146.json) | trend\_pullback | bounded\_fallback | 0.448 | -465.113 | 10.36% | 12 | DD stop | n/a | n/a | n/a | n/a | 0.448 | 0.357 | 0.581 |
| [G1 #10](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_5456cad543e2517255e5.json) | trend\_breakout | bounded\_fallback | 0.428 | -626.780 | 11.12% | 15 | DD stop | n/a | n/a | n/a | n/a | 0.428 | 0.525 | 0.402 |
| [G1 #11](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_fe92aff98afdd17dbf37.json) | trend\_pullback | bounded\_fallback | 0.307 | -632.052 | 10.53% | 12 | DD stop | n/a | n/a | n/a | n/a | 0.307 | 0.352 | 0.581 |
| [G1 #12](https://github.com/ayabenz/mt5/blob/ea-ci/research/strategy_experiments_risk2_dailydd5/experiment_cb46e3a0e02dfe26b1cc.json) | trend\_breakout | bounded\_fallback | 0.468 | -441.992 | 10.34% | 11 | DD stop | n/a | n/a | n/a | n/a | 0.468 | 0.291 | 0.499 |

