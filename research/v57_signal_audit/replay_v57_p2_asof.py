#!/usr/bin/env python3
"""Independent V5.7 closed-bar MTF signal replay from MT5 as-of snapshots + ordered BID/ASK.
Modes: parity (original latest-closed-only) and full (backfill historical M5 bars).
NEVER infers a fill from an activation. Never accesses unclosed HTF data.
"""
import argparse,csv,json,math,pathlib,collections
from dataclasses import dataclass
from datetime import datetime,timezone

FRAMES=("m5","m15","m30","h1","h4","d1")
PERIOD={"m5":300,"m15":900,"m30":1800,"h1":3600,"h4":14400,"d1":86400}
def read_rows(path):
    with open(path,encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def ff(r,name):return float(r[name])
def ii(r,name):return int(r[name])
def trend(row,tf):
    f,s,c=(ff(row,tf+"_"+k) for k in ("ema_fast","ema_slow","close"))
    return 1 if f>s and c>s else -1 if f<s and c<s else 0
def bull(row,point):
    o,h,l,c,po,pc=(ff(row,k) for k in ("m5_o","m5_h","m5_l","m5_c","m5_prev_o","m5_prev_c"))
    return c>o and (min(o,c)-l>=max(abs(c-o),point)*1.3 or (pc<po and o<=pc and c>=po))
def bear(row,point):
    o,h,l,c,po,pc=(ff(row,k) for k in ("m5_o","m5_h","m5_l","m5_c","m5_prev_o","m5_prev_c"))
    return c<o and (h-max(o,c)>=max(abs(c-o),point)*1.3 or (pc>po and o>=pc and c<=po))
def validate_asof(rows):
    if not rows:raise ValueError("No as-of M5 snapshots")
    last=0; gaps=0
    for r in rows:
        decision=ii(r,"bar_close_s")
        if decision<=last or decision!=ii(r,"m5_open_s")+300:
            raise ValueError("Unordered or mismatched M5 closed bar")
        last=decision
        if ii(r,"backfilled"):gaps+=1
        for tf in FRAMES:
            bar=ii(r,tf+"_closed_open")
            shift=ii(r,tf+"_shift")
            if shift<1 or bar+PERIOD[tf]>decision:
                raise ValueError("LOOKAHEAD: "+tf+" at "+str(decision))
        if not all(math.isfinite(ff(r,k)) for tf in FRAMES for k in
                   (tf+"_ema_fast",tf+"_ema_slow",tf+"_adx",tf+"_rsi",tf+"_atr")):
            raise ValueError("Nonfinite MTF indicator value")
    return gaps
@dataclass
class Setup:
    kind:str
    direction:int
    born:int
    activated:int
    lo:float
    hi:float
    sl:float
    tp1:float
    tp2:float
    initially_far:bool
    source:str=""
    sid:str=""
    origin_id:str=""
    touched:bool=False
    missed:bool=False
    alt_created:bool=False

class Replay:
    def __init__(self,point):
        self.point=point
        self.main=None;self.counter=None;self.alt=None
        self.early=0
        self.last=None
        self.events=[]
        self.serial=0
        self.ambiguous_initial_threshold=0
        self.counts=collections.Counter()
    def emit(self,kind,d,phase,bar,ts,lo=0,hi=0,sl=0,tp1=0,tp2=0,sid="",origin_id=""):
        self.serial+=1
        self.events.append(dict(event_seq=self.serial,kind=kind,direction=d,phase=phase,
          bar_time=bar,tick_time_msc=ts,zone_low=round(lo,8),
          zone_high=round(hi,8),sl=round(sl,8),tp1=round(tp1,8),tp2=round(tp2,8),
          setup_id=sid,origin_id=origin_id,source="P2_ASOF_NONTRADING"))
        self.counts[(kind,phase)]+=1
    def activate(self,kind,d,r,ts,bid,ask,source="",origin_id=""):
        ema=ff(r,"m5_ema_fast");atr=ff(r,"m5_atr")
        half=atr*.25;lo=ema-half;hi=ema+half
        sl=lo-1.5*atr if d==1 else hi+1.5*atr
        tp1=hi+(hi-sl) if d==1 else lo-(sl-lo)
        tp2=hi+1.8*(hi-sl) if d==1 else lo-1.8*(sl-lo)
        px=bid if d==1 else ask
        # Quotes exported by MT5 at symbol precision can be ambiguous at the
        # missed-entry threshold. Never invent an ALT from a boundary-uncertain
        # setup: conservatively mark it already-far inside half a tick.
        boundary=(hi+.8*atr if d==1 else lo-.8*atr)
        if abs(px-boundary)<=self.point/2+1e-10:
            self.ambiguous_initial_threshold+=1
        initially_far=(px>=boundary-self.point/2 if d==1 else px<=boundary+self.point/2)
        s=Setup(kind,d,ii(r,"m5_open_s"),ts,lo,hi,sl,tp1,tp2,initially_far,source)
        s.sid=f"{kind}-{ts}-{len(self.events)+1}"
        s.origin_id=origin_id
        self.emit(kind,d,"ACTIVATED",s.born,ts,lo,hi,sl,tp1,tp2,s.sid,s.origin_id)
        phase=("CREATED_BEYOND_THRESHOLD" if initially_far else
               "CREATED_IN_ZONE" if lo<=px<=hi else "CREATED_AWAY")
        self.emit(kind,d,phase,s.born,ts,lo,hi,sl,tp1,tp2,s.sid,s.origin_id)
        if kind=="ALT":
            self.emit(kind,d,"ORIGIN_LINK",s.born,ts,lo,hi,sl,tp1,tp2,s.sid,s.origin_id)
        return s
    def on_bar(self,r,ts,bid,ask):
        self.last=r
        t={tf:trend(r,tf) for tf in FRAMES}
        d5=t["m5"];d15=t["m15"];d30=t["m30"]
        rbull=bull(r,self.point);rbear=bear(r,self.point)
        rsi=ff(r,"m5_rsi");adx=ff(r,"m5_adx")
        pdi=ff(r,"m5_pdi");mdi=ff(r,"m5_mdi")
        ema=ff(r,"m5_ema_fast");atr=ff(r,"m5_atr")
        bar=ii(r,"m5_open_s")
        # ALT checks PRECEDE EARLY/MAIN/COUNTER, just like V5.7 OnCalculate.
        for origin in (self.main,self.counter):
            if not origin or not origin.missed or origin.alt_created or self.alt:continue
            pullback=ff(r,"m5_h")>=ema-.2*atr and ff(r,"m5_l")<=ema+.2*atr
            d=origin.direction
            if (pullback and adx>=15 and
                ((d==1 and ff(r,"m5_c")>ema and rbull and rsi>45 and pdi>mdi) or
                 (d==-1 and ff(r,"m5_c")<ema and rbear and rsi<55 and mdi>pdi))):
                self.alt=self.activate("ALT",d,r,ts,bid,ask,origin_id=origin.sid)
                origin.alt_created=True
        aligned=d5 if d5==d15==d30 else 0
        early=(aligned if aligned and adx>=15 and
           ((aligned==1 and pdi>mdi and rsi>50) or
            (aligned==-1 and mdi>pdi and rsi<50)) else 0)
        if early:
            if early!=self.early:
                self.emit("EARLY",early,"WARNING",bar,ts)
                self.early=early
        else:self.early=0
        mainbuy=aligned==1 and rsi>50 and pdi>mdi and adx>=20 and rbull
        mainsell=aligned==-1 and rsi<50 and mdi>pdi and adx>=20 and rbear
        if self.main is None and (mainbuy or mainsell):
            self.main=self.activate("MAIN",1 if mainbuy else -1,r,ts,bid,ask)
        close=ff(r,"m5_c");near=atr*.5
        sr_source=""
        support=False;resistance=False
        # Source src is overwritten by later overlapping TFs.
        for tf in ("m30","h1","h4","d1"):
            if abs(close-ff(r,tf+"_support"))<=near:
                support=True;sr_source="SUPPORT "+tf
        for tf in ("m30","h1","h4","d1"):
            if abs(close-ff(r,tf+"_resistance"))<=near:
                resistance=True;sr_source="RESISTANCE "+tf
        rsi_prev=ff(r,"rsi5_prev")
        cbuy=(d30==-1 or d15==-1) and support and rbull and rsi>rsi_prev and pdi>mdi and adx>=15
        csell=(d30==1 or d15==1) and resistance and rbear and rsi<rsi_prev and mdi>pdi and adx>=15
        if self.counter is None and (cbuy or csell):
            self.counter=self.activate("COUNTER",1 if cbuy else -1,r,ts,bid,ask,sr_source)
    def on_tick(self,ts,bid,ask):
        # MQL5 calls MonitorMissedEntry after evaluating the latest closed M5 candle.
        atr=ff(self.last,"m5_atr") if self.last else 0
        for s in (self.main,self.counter):
            if s is None or s.touched or s.missed or s.alt_created or s.initially_far or ts<=s.activated:continue
            px=bid if s.direction==1 else ask
            if s.lo<=px<=s.hi:
                s.touched=True
                self.emit(s.kind,s.direction,"TOUCHED_POST_ACTIVATION",s.born,ts,
                          s.lo,s.hi,s.sl,s.tp1,s.tp2,s.sid,s.origin_id)
            elif atr>0 and (px>s.hi+.8*atr if s.direction==1 else px<s.lo-.8*atr):
                s.missed=True
                self.emit(s.kind,s.direction,"MISSED_POST_ACTIVATION",s.born,ts,
                          s.lo,s.hi,s.sl,s.tp1,s.tp2,s.sid,s.origin_id)
        # Original manages all 3 setup levels even without a broker fill.
        for field in ("main","counter","alt"):
            s=getattr(self,field)
            if not s:continue
            px=bid if s.direction==1 else ask
            sl=(px<=s.sl if s.direction==1 else px>=s.sl)
            tp=(px>=s.tp2 if s.direction==1 else px<=s.tp2)
            if sl or tp:
                self.emit(s.kind,s.direction,"SL_NO_FILL" if sl else "TP2_NO_FILL",s.born,ts,
                          s.lo,s.hi,s.sl,s.tp1,s.tp2,s.sid,s.origin_id)
                setattr(self,field,None)

def replay(ticks_path,snapshots,mode,point):
    runner=Replay(point);ix=0;last=-1;n=0;backfilled=0
    with open(ticks_path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not {"time_msc","bid","ask"}.issubset(reader.fieldnames or []):
            raise ValueError("Invalid tick schema")
        for tick in reader:
            ts=int(tick["time_msc"]);bid=float(tick["bid"]);ask=float(tick["ask"])
            if ts<last or not(0<bid<=ask):raise ValueError("Tick sequence invalid")
            last=ts;n+=1
            while ix<len(snapshots) and ii(snapshots[ix],"observed_tick_msc")<=ts:
                row=snapshots[ix]
                if (mode=="full" or not ii(row,"backfilled")):
                    runner.on_bar(row,ts,bid,ask)
                else:backfilled+=1
                ix+=1
            runner.on_tick(ts,bid,ask)
    if ix!=len(snapshots):raise ValueError("Snapshots exceed captured tick range")
    return runner,n,backfilled
def observed_events(path):
    rows=read_rows(path)
    return [r for r in rows if r["phase"] in ("ACTIVATED","WARNING")]
def signatures(events):
    return [(e["kind"],int(e["direction"]),e["phase"],int(e["tick_time_msc"])) for e in events]
def compare(predicted,actual):
    a=collections.Counter(signatures(predicted))
    b=collections.Counter(signatures(actual))
    missing=b-a;extra=a-b
    return {"predicted":len(predicted),"observed":len(actual),
      "matched":sum((a&b).values()),
      "missing":sum(missing.values()),"extra":sum(extra.values()),
      "missing_samples":[str(x) for x in list(missing.elements())[:30]],
      "extra_samples":[str(x) for x in list(extra.elements())[:30]]}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ticks",required=True);p.add_argument("--asof",required=True)
    p.add_argument("--oracle-events",required=True);p.add_argument("--report",required=True)
    p.add_argument("--replayed-events",required=True);p.add_argument("--mode",choices=["parity","full"],default="parity")
    p.add_argument("--point",type=float,default=.01)
    p.add_argument("--require-parity",action="store_true")
    a=p.parse_args()
    rows=read_rows(a.asof);gaps=validate_asof(rows)
    engine,n,skipped=replay(a.ticks,rows,a.mode,a.point)
    actual=observed_events(a.oracle_events)
    predicted=[r for r in engine.events if r["phase"] in ("ACTIVATED","WARNING")]
    result=compare(predicted,actual) if a.mode=="parity" else {}
    report={"status":"ASOF_MTF_REPLAY_RESEARCH","mode":a.mode,"ticks":n,
        "closed_m5_snapshots":len(rows),"backfilled_m5_snapshots":gaps,
        "skipped_backfill_parity_mode":skipped,
        "conservative_half_tick_boundary_classifications":engine.ambiguous_initial_threshold,
        "signal_counts":{"/".join(k):v for k,v in engine.counts.items()},
        "parity":result,"limits":["Not a broker fill simulator",
        "As-of snapshots use closed MT5 indicator buffers and strict TF boundaries",
        "Full-mode divergences from original P0 latest-only sampling are expected"]}
    with open(a.replayed_events,"w",newline="",encoding="utf-8") as f:
        fields=["event_seq","kind","direction","phase","bar_time","tick_time_msc","zone_low","zone_high","sl","tp1","tp2","setup_id","origin_id","source"]
        wr=csv.DictWriter(f,fieldnames=fields);wr.writeheader();wr.writerows(engine.events)
    pathlib.Path(a.report).write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    if a.require_parity and (result["missing"] or result["extra"]):
        raise SystemExit("ASOF_ORACLE_SIGNAL_PARITY_FAILED")
if __name__=="__main__":main()
