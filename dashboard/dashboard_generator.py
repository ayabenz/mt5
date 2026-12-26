#!/usr/bin/env python3
"""Build a read-only, auditable AI research dashboard from live GitHub evidence.

Never execute model output, change trading strategy, or claim training is approved.
No third-party dependencies; this script runs on GitHub-hosted runners.
"""
import base64
import datetime as dt
import json
import math
import re
import subprocess
from pathlib import Path

REPO="ayabenz/mt5"
ROOT="repos/"+REPO
BRANCH="ea-ci"
WORKFLOW="ai-strategy-lab.yml"
EXPERIMENT_DIR="research/strategy_experiments_risk2_dailydd5"
BUDGET=12
REQUIRED_RISK={"risk_per_trade_pct":2.0,"daily_dd_pct":5.0,"max_total_dd_pct":10.0}
RUN_URL="https://github.com/"+REPO+"/actions/runs/"
EXPERIMENT_URL="https://github.com/"+REPO+"/blob/"+BRANCH+"/"

def api(path):
    data=subprocess.check_output(["gh","api",path],timeout=40)
    return json.loads(data)

def safe_text(s,limit=160):
    """Never inject untrusted AI/model markdown or multiline instructions."""
    s=str(s).replace("\r"," ").replace("\n"," ").strip()[:limit]
    s=s.replace("<","&lt;").replace(">","&gt;")
    return re.sub(r"([\\`*_{}\[\]()<>|#~!])",r"\\\1",s)

def number(n):
    if n is None or isinstance(n,bool) or not isinstance(n,(int,float)) or not math.isfinite(n):
        return "n/a"
    return f"{n:.3f}"

def money(n):
    if n is None or not isinstance(n,(int,float)) or not math.isfinite(n):
        return "n/a"
    return f"{n:,.0f}".replace(",",".")

def pct(n):
    if n is None or not isinstance(n,(int,float)) or not math.isfinite(n):
        return "n/a"
    return f"{n*100:.2f}%"

def read_experiments(fetch,directory=EXPERIMENT_DIR):
    listing=fetch(ROOT+"/contents/"+directory+"?ref="+BRANCH)
    if not isinstance(listing,list):
        raise ValueError("Experiment directory does not contain a file listing")
    paths=sorted(x["path"] for x in listing if x.get("type")=="file" and
        re.fullmatch(r"experiment_[0-9a-f]{20}\.json",x.get("name","")))
    if len(paths)!=len(listing) or len(paths)>BUDGET:
        raise ValueError("Unexpected experiment files or exceeded budget")
    experiments=[]
    for p in paths:
        response=fetch(ROOT+"/contents/"+p+"?ref="+BRANCH)
        if response.get("encoding")!="base64":
            raise ValueError("Unexpected GitHub file encoding")
        raw=base64.b64decode(response["content"],validate=False)
        d=json.loads(raw)
        if (d.get("risk_policy")!=REQUIRED_RISK
            or d.get("strategy_approved") is not False
            or d.get("training_only") is not True
            or d.get("training_start")!="2023-01-01"
            or d.get("training_end_exclusive")!="2025-05-01"
            or d.get("candidate_id") not in p):
            raise ValueError("Experiment violates campaign provenance")
        if not isinstance(d.get("candidate_result"),dict) or not isinstance(d.get("candidate"),dict):
            raise ValueError("Malformed metrics or strategy spec")
        d["_path"]=p
        experiments.append(d)
    experiments.sort(key=lambda e:e["experiment_sequence"])
    sequences=[d["experiment_sequence"] for d in experiments]
    if sequences!=list(range(1,len(sequences)+1)):
        raise ValueError("Experiment sequence inconsistent")
    return experiments

def read_campaign(fetch):
    """Use the newest immutable generation; preserve historical generation 1."""
    tree=fetch(ROOT+"/git/trees/"+BRANCH+"?recursive=1")
    if tree.get("truncated"):
        raise ValueError("Incomplete campaign tree")
    generations=sorted({int(x["path"].split("/generation_")[1][:3])
        for x in tree.get("tree",[]) if x.get("type")=="blob" and
        x["path"].startswith("research/strategy_campaigns/generation_") and
        "/experiment_" in x["path"]})
    if not generations:
        return 1,read_experiments(fetch),0
    g=generations[-1]
    prefix=f"research/strategy_campaigns/generation_{g:03d}"
    completed_prior=12*(g-1)
    return g,read_experiments(fetch,prefix),completed_prior

def summarize(experiments,runs,jobs,generation=1,previous_count=0):
    if not isinstance(runs,list) or not runs:
        raise ValueError("Missing Strategy Lab run history")
    latest=runs[0]
    active=latest["status"]!="completed"
    ongoing=[j for j in jobs if j.get("status") not in ("completed",)]
    current=ongoing[0] if ongoing else None
    count=len(experiments)
    if active:
        stage=current.get("name","queued") if current else "queued"
        step=next((s["name"] for s in (current or {}).get("steps",[])
                    if s.get("status")=="in_progress"),None)
        now=f"Sedang berjalan: {safe_text(stage)}"
        if step:now+=" — "+safe_text(step)
    elif count>=BUDGET:
        now=f"Generasi {generation} selesai (12/12); menunggu audit dan resume kampanye berikutnya."
    elif latest.get("conclusion")=="failure":
        now="Eksperimen terakhir gagal; periksa log dan watchdog."
    else:
        now="Tidak ada job aktif pada pemeriksaan terakhir."
    if count>=BUDGET:
        next_task="Audit expectancy dan robustness, lalu segera mulai generasi berikutnya jika hipotesis baru yang valid tersedia; tidak ada batas satu kampanye per hari."
    elif active:
        next_task="Selesaikan job berjalan, verifikasi hasil, lalu lanjut hanya jika masih ada slot."
    elif latest.get("conclusion")=="failure":
        next_task="Diagnosa kegagalan; retry otomatis hanya untuk infrastruktur sementara yang diizinkan."
    else:
        next_task="Menunggu workflow berikutnya; kandidat baru belum diketahui sebelum proposal dibuat."
    best=max((d for d in experiments if isinstance(d["candidate_result"].get("profit_factor"),(int,float))),
             key=lambda x:x["candidate_result"]["profit_factor"],default=None)
    return {"count":count,"budget":BUDGET,"generation":generation,
            "historical_completed_count":previous_count,"now":now,"next":next_task,
            "latest_run_id":latest["id"],"latest_run_status":latest["status"],
            "latest_run_conclusion":latest.get("conclusion"),
            "last_run_created_at":latest.get("created_at"),
            "best_candidate_id":best["candidate_id"] if best else None,
            "best_pf":best["candidate_result"]["profit_factor"] if best else None,
            "strategy_approved":False,
            "risk_policy":REQUIRED_RISK,
            "experiment_data_window":"2023-01-01 to 2025-04-30 (training only)",
            "note":"Python bid/ask M1 bar-proxy; news/MT5 real tick parity not proven."}

def render(experiments,runs,jobs,generation=1,previous_count=0):
    snap=summarize(experiments,runs,jobs,generation,previous_count)
    latest=runs[0]
    recent=experiments[-1] if experiments else None
    best=next((e for e in experiments if e["candidate_id"]==snap["best_candidate_id"]),None)
    bad=[r for r in runs[:20] if r.get("conclusion")=="failure"]
    head=[
        "# AI Agent Dashboard — XAUUSD",
        "",
        "> **Otomatis dari bukti GitHub, bukan prediksi profit.** Semua eksperimen adalah penelitian training Python. Tidak ada EA yang disetujui untuk akun real.",
        "",
        "## Now — sedang dikerjakan",
        "",
        f"**{snap['now']}**",
        "",
        f"- Run terakhir: [#{latest['id']}]({RUN_URL}{latest['id']}) — `{safe_text(latest['status'])}` / `{safe_text(latest.get('conclusion') or 'belum selesai')}`.",
        f"- Waktu mulai run: `{safe_text(latest.get('created_at') or 'n/a')}` (UTC).",
        f"- Generasi saat ini: **{generation}**, progress **{len(experiments)} / {BUDGET}**; selesai pada generasi sebelumnya: **{previous_count}**.",
        "- Risk policy: **2%/transaksi · 5% daily DD · 10% total DD**.",
        "",
        "## Done — yang sudah selesai",
        "",
        "| # | Origin | Entry | PF | Net PnL (IDR) | Max DD | Trades | Hasil |",
        "|---:|---|---|---:|---:|---:|---:|---|",
    ]
    for d in experiments:
        r=d["candidate_result"]
        halted=r.get("halted_by_total_dd") is True
        outcome="DD stop" if halted else "Training only"
        head.append("| "+ " | ".join([
            f"[{d['experiment_sequence']}]({EXPERIMENT_URL}{d['_path']})",
            safe_text(d.get("origin","unknown"),40),
            safe_text(d["candidate"].get("entry","unknown"),40),
            number(r.get("profit_factor")),
            money(r.get("net_closed_pnl_idr")),
            pct(r.get("max_equity_drawdown_estimate")),
            str(r.get("trades","n/a")),outcome])+" |")
    if not experiments:head.append("| — | — | — | — | — | — | — | Belum ada hasil |")
    head.extend(["","## Strategy — strategi yang dipakai",""])
    if recent:
        c=recent["candidate"]
        head.extend([
            f"**Strategi terakhir yang dipublikasikan:** [eksperimen #{recent['experiment_sequence']}]({EXPERIMENT_URL}{recent['_path']}) — `{safe_text(c.get('entry','unknown'))}`.",
            "",
            f"- BUY RSI: **{c.get('rsi_floor_buy','?')}–{c.get('rsi_ceiling_buy','?')}**; SELL RSI: **{c.get('rsi_floor_sell','?')}–{c.get('rsi_ceiling_sell','?')}**.",
            f"- Minimum body: **{c.get('min_body','?')}**; relative volume: **{c.get('min_relative_volume','?')}**; trend separation/ATR: **{c.get('min_trend_atr','?')}**.",
            f"- Asal proposal: `{safe_text(recent.get('origin','unknown'))}`.",
            f"- Hipotesis: {safe_text(recent.get('hypothesis','none'),300)}.",
            "",
            "Catatan: ini strategi **terakhir selesai**, bukan klaim strategi yang sedang diuji. Kandidat yang sedang berjalan dapat dilihat pada artifact `training-strategy-hypothesis` di run aktif.",
        ])
    else:head.append("Belum ada strategi terpublikasi.")
    # Newer experiments include audited aggregate trade diagnostics; earlier
    # campaigns remain readable without inventing missing observations.
    if recent and isinstance(recent.get("diagnosis"),dict):
        d=recent["diagnosis"]
        r=d.get("realized_r",{})
        stress=recent.get("execution_cost_stress",{})
        head.extend([
            "",
            "## Failure diagnosis — bukti transaksi (training)",
            "",
            f"- Observasi utama: `{safe_text(d.get('primary_observation','unavailable'))}`.",
            f"- Realized average R: **{number(r.get('mean'))}**; transaksi: **{d.get('trade_count','n/a')}**.",
            f"- Exit: stop **{d.get('exit_reasons',{}).get('stop',0)}**; take **{d.get('exit_reasons',{}).get('take',0)}**.",
            f"- Exit pada entry bar: **{d.get('entry_bar_exit_count',0)}**; gap stop: **{d.get('gap_stop_count',0)}**.",
            f"- Hipotesis (bukan sebab kausal terbukti): {safe_text(', '.join(d.get('hypotheses_not_proven_causes',[])),280)}.",
        ])
        if isinstance(stress,dict):
            sr=stress.get("result",{})
            head.extend([
                f"- Cost stress (komisi USD 7/lot/sisi, slippage USD 0,10/oz): PF **{number(sr.get('profit_factor'))}**, net **Rp{money(sr.get('net_closed_pnl_idr'))}**.",
            ])
        shadow=recent.get("low_risk_diagnostic")
        if isinstance(shadow,dict) and shadow.get("shadow_only") is True:
            sr=shadow.get("result",{})
            sd=shadow.get("diagnosis",{})
            head.extend([
                "",
                "### Full-period shadow diagnostics — NOT for EA promotion",
                "",
                "- Risk: **0.1%/transaksi** dengan lot pecahan sintetis; ambang DD dicatat, bukan penghenti trading.",
                f"- Full-training trades: **{sr.get('trades','n/a')}**; PF: **{number(sr.get('profit_factor'))}**; average realized R: **{number(sd.get('realized_r',{}).get('mean'))}**.",
                f"- Observed max drawdown: **{pct(sr.get('max_equity_drawdown_estimate'))}**; final open position: **{safe_text(sr.get('open_position_at_end','n/a'))}**.",
                "- Hasil shadow bukan estimasi eksekusi broker dan **tidak dipakai** untuk meloloskan kandidat ke validation.",
            ])

    head.extend(["","## Performance — kualitas riset",""])
    if best:
        r=best["candidate_result"]
        head.extend([
            f"- PF tertinggi **pada training**: **{number(r.get('profit_factor'))}**, eksperimen [#{best['experiment_sequence']}]({EXPERIMENT_URL}{best['_path']}).",
            f"- Kandidat PF tertinggi: **{r.get('trades','?')} transaksi**, net **Rp{money(r.get('net_closed_pnl_idr'))}**, max DD **{pct(r.get('max_equity_drawdown_estimate'))}**.",
        ])
    head.extend([
        "- Status promosi EA: **BELUM DISETUJUI**. Profit factor tinggi pada training saja tidak membuktikan kelayakan.",
        "- Data: Dukascopy XAUUSD M1 bid/ask OHLCV; **training Januari 2023–April 2025**.",
        "- Belum ada pengujian independen terhadap historis berita USD, parity real-tick MT5, maupun forward demo untuk kandidat Strategy Lab.",
        "",
        "## Next — pekerjaan berikutnya",
        "",
        f"**{snap['next']}**",
        "",
        "## Errors — kegagalan dan pemulihan",
        "",
    ])
    if bad:
        for r in bad[:5]:
            head.append(f"- [Run #{r['id']}]({RUN_URL}{r['id']}) — `failure` (lihat job log; tidak otomatis berarti strategi buruk).")
    else:
        head.append("- Tidak ada run berstatus `failure` dalam hingga 20 run Strategy Lab terbaru yang diperiksa.")
    head.extend([
        "- Watchdog: hanya mengulang satu kali kegagalan infrastruktur sementara yang diizinkan; kegagalan validasi strategi tidak diulang otomatis.",
        "",
        "## Links",
        "",
        "- [Workflow Strategy Lab](https://github.com/ayabenz/mt5/actions/workflows/ai-strategy-lab.yml)",
        "- [Audit antar-generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research/strategy_campaigns/audits)",
        "- [Semua hasil eksperimen dan generasi](https://github.com/ayabenz/mt5/tree/ea-ci/research)",
        "- [AI Agent Journal](https://github.com/ayabenz/mt5/issues/3)",
        "- [Commit development branch](https://github.com/ayabenz/mt5/commits/ea-ci/)",
        "",
        "---",
        "",
        "Dashboard dihasilkan otomatis setelah run Strategy Lab selesai, dengan pemeriksaan terjadwal tiap jam sebagai cadangan. Data berasal dari GitHub API, tidak dari estimasi model bahasa.",
        "",
    ])
    return "\n".join(head),snap

def read_history(fetch, cache=None):
    """Read every published Strategy Lab experiment from one pinned Git tree.

    Cache only immutable blob-addressed reports; never count hypothetical slots.
    No market-data downloads or trading execution.
    """
    from concurrent.futures import ThreadPoolExecutor
    tree=fetch(ROOT+"/git/trees/"+BRANCH+"?recursive=1")
    if tree.get("truncated"):
        raise ValueError("Incomplete campaign tree")
    entries=[]
    for item in tree.get("tree",[]):
        path=item.get("path","")
        parent,_,name=path.rpartition("/")
        if item.get("type")!="blob" or not name.startswith("experiment_") or not name.endswith(".json"):
            continue
        identity=name[11:-5]
        if len(identity)!=20 or any(c not in "0123456789abcdef" for c in identity):
            continue
        if parent==EXPERIMENT_DIR:
            gen=1
        elif parent.startswith("research/strategy_campaigns/generation_"):
            suffix=parent.rsplit("_",1)[-1]
            if not suffix.isdigit():continue
            gen=int(suffix)
        else:
            continue
        entries.append((gen,identity,path,item["sha"]))
    if not entries:
        raise ValueError("No published Strategy Lab reports")
    old={x.get("_path"):x for x in (cache or []) if isinstance(x,dict)}
    def load(entry):
        gen,identity,path,sha=entry
        d=old.get(path,{})
        if d.get("_blob_sha")!=sha:
            response=fetch(ROOT+"/git/blobs/"+sha)
            if response.get("encoding")!="base64":
                raise ValueError("Unexpected report encoding")
            d=json.loads(base64.b64decode(response["content"]))
        if (d.get("candidate_id")!=identity or d.get("generation",1)!=gen
            or d.get("risk_policy")!=REQUIRED_RISK
            or d.get("strategy_approved") is not False
            or d.get("training_only") is not True
            or d.get("training_start")!="2023-01-01"
            or d.get("training_end_exclusive")!="2025-05-01"
            or not isinstance(d.get("candidate_result"),dict)
            or not isinstance(d.get("candidate"),dict)):
            raise ValueError("Invalid campaign provenance: "+path)
        # Retain only dashboard-relevant evidence; no raw trades or model prose.
        keys=("candidate_id","experiment_sequence","candidate","candidate_result",
              "origin","provider_name","provider_category","risk_policy","training_only",
              "training_start","training_end_exclusive","strategy_approved","diagnosis",
              "hypothesis","execution_cost_stress","low_risk_diagnostic",
              "independent_training_years","research_evaluation","baseline")
        out={k:d[k] for k in keys if k in d}
        if isinstance(out.get("diagnosis"),dict):
            keep=("primary_observation","realized_r","trade_count","exit_reasons",
                  "entry_bar_exit_count","gap_stop_count","hypotheses_not_proven_causes")
            out["diagnosis"]={k:out["diagnosis"][k] for k in keep if k in out["diagnosis"]}
        if isinstance(out.get("low_risk_diagnostic"),dict):
            shadow=out["low_risk_diagnostic"]
            result=shadow.get("result") or {}
            out["low_risk_diagnostic"]={"shadow_only":shadow.get("shadow_only"),
                "result":{k:result[k] for k in ("profit_factor","trades",
                 "max_equity_drawdown_estimate","net_closed_pnl_idr","open_position_at_end") if k in result},
                "diagnosis":{"realized_r":(shadow.get("diagnosis") or {}).get("realized_r",{})}}
        out.pop("research_evaluation",None)
        out.pop("baseline",None)
        out.update({"generation":gen,"_path":path,"_blob_sha":sha})
        return out
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows=list(pool.map(load,entries))
    rows.sort(key=lambda d:(d["generation"],d["experiment_sequence"]))
    if len({d["candidate_id"] for d in rows})!=len(rows):
        raise ValueError("Duplicate candidate IDs")
    groups={}
    for d in rows:groups.setdefault(d["generation"],[]).append(d)
    if sorted(groups)!=list(range(1,max(groups)+1)):
        raise ValueError("Missing generation")
    for gen,items in groups.items():
        if ([d["experiment_sequence"] for d in items]!=list(range(1,len(items)+1))
            or len(items)>BUDGET or (gen<max(groups) and len(items)!=BUDGET)):
            raise ValueError("Incomplete or invalid generation")
    return rows

def render_history(rows):
    """Separate primary and shadow rankings; missing historical metrics stay n/a."""
    def metrics(d,kind):
        if kind=="primary":return d["candidate_result"]
        return (d.get(kind) or {}).get("result") or {}
    def pf(d,kind):
        v=metrics(d,kind).get("profit_factor")
        return v if type(v) in (int,float) and math.isfinite(v) else -1
    def ref(d):
        return f"[G{d['generation']} #{d['experiment_sequence']}]({EXPERIMENT_URL}{d['_path']})"
    def strategy(d):
        c=d["candidate"]
        kinds=", ".join(str(i.get("kind","")) for i in c.get("indicators",[]) if isinstance(i,dict))
        return safe_text(c.get("entry","unknown")+(" — "+kinds if kinds else ""),150)
    def row(d):
        p=metrics(d,"primary")
        sh=metrics(d,"low_risk_diagnostic")
        cost=metrics(d,"execution_cost_stress")
        years=d.get("independent_training_years") or {}
        return "| "+" | ".join([ref(d),strategy(d),safe_text(d.get("origin","unknown")),
          number(p.get("profit_factor")),money(p.get("net_closed_pnl_idr")),
          pct(p.get("max_equity_drawdown_estimate")),str(p.get("trades","n/a")),
          "DD stop" if p.get("halted_by_total_dd") is True else "Training only",
          number(sh.get("profit_factor")),str(sh.get("trades","n/a")),
          pct(sh.get("max_equity_drawdown_estimate")),number(cost.get("profit_factor")),
          *[number((years.get(str(y)) or {}).get("profit_factor")) for y in (2023,2024,2025)]])+" |"
    header=["| Eksperimen | Strategi / indikator | Origin | PF normal | PnL IDR | DD normal | Trades | Status | PF shadow | Trades shadow | DD shadow | PF stress | PF 2023 | PF 2024 | PF Jan-Apr 2025 |",
            "|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    out=["## Riwayat seluruh generasi Strategy Lab","",
         f"**{len(rows)} eksperimen terpublikasi, {len({d['generation'] for d in rows})} generasi.**",
         "","Normal: risk 2%, daily DD 5%, total DD 10%. Shadow: risk sintetis 0.1%, tanpa penghentian DD; bukan eksekusi broker. n/a = tidak tercatat. Semua hasil training, bukan validasi independen. Ranking tidak meloloskan EA.","",
         "### Ringkasan per generasi","",
         "| Generasi | Selesai | PF normal terbaik | Kandidat | PF shadow terbaik | Kandidat | DD stop |",
         "|---:|---:|---:|---|---:|---|---:|"]
    groups={}
    for d in rows:groups.setdefault(d["generation"],[]).append(d)
    for g,items in sorted(groups.items()):
        p=max(items,key=lambda d:pf(d,"primary"))
        sh=max(items,key=lambda d:pf(d,"low_risk_diagnostic"))
        out.append(f"| {g} | {len(items)}/{BUDGET} | {number(pf(p,'primary')) if pf(p,'primary')>=0 else 'n/a'} | {ref(p)} | {number(pf(sh,'low_risk_diagnostic')) if pf(sh,'low_risk_diagnostic')>=0 else 'n/a'} | {ref(sh) if pf(sh,'low_risk_diagnostic')>=0 else 'n/a'} | {sum(d['candidate_result'].get('halted_by_total_dd') is True for d in items)} |")
    for kind,title in (("primary","Top 10 PF normal (bukan bukti robustness)"),("low_risk_diagnostic","Top 10 PF shadow (minimal 300 transaksi diagnostik)")):
        ranked=[d for d in rows if pf(d,kind)>=0 and (kind=="primary" or metrics(d,kind).get("trades",0)>=300)]
        out.extend(["","### "+title,"",*header])
        out.extend(row(d) for d in sorted(ranked,key=lambda d:pf(d,kind),reverse=True)[:10])
    out.extend(["","### Semua eksperimen (urut generasi dan nomor)",""])
    for g,items in sorted(groups.items(),reverse=True):
        out.extend([f"#### Generasi {g} — {len(items)}/{BUDGET}","",*header])
        out.extend(row(d) for d in items)
        out.append("")
    return "\n".join(out)+"\n"

def main():
    out=Path("dashboard")
    try:
        previous=json.loads((out/"snapshot.json").read_text(encoding="utf-8")).get("history",[])
    except (OSError,ValueError,AttributeError):
        previous=[]
    history=read_history(api,previous)
    generation=history[-1]["generation"]
    experiments=[d for d in history if d["generation"]==generation]
    previous_count=len(history)-len(experiments)
    data=api(ROOT+"/actions/workflows/"+WORKFLOW+"/runs?branch="+BRANCH+"&per_page=20")
    runs=data["workflow_runs"]
    if not runs:raise ValueError("No real Strategy Lab runs")
    latest=runs[0]
    jobs=api(ROOT+"/actions/runs/"+str(latest["id"])+"/jobs?per_page=100").get("jobs",[])
    doc,snap=render(experiments,runs,jobs,generation,previous_count)
    out=Path("dashboard")
    out.mkdir(parents=True,exist_ok=True)
    doc += "\n"+render_history(history)
    snap["history"]=history
    snap["total_experiments"]=len(history)
    (out/"README.md").write_text(doc,encoding="utf-8")
    (out/"snapshot.json").write_text(json.dumps(snap,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n")
    print("DASHBOARD_GENERATED",snap["count"],"/",snap["budget"],"latest_run",snap["latest_run_id"])

if __name__=="__main__":
    main()
