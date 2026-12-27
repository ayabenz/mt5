"""One authenticated training-month transition of the P15 continuous account state.

The output checkpoint may be used for the *next adjacent training month*.
Never combine separate monthly backtests as though equity were continuous.
"""
import argparse,gzip,hashlib,json
from pathlib import Path
import pandas as pd
from research.g11_6.p14_tick_archive import validate_month
from research.g11_6.p15_p16_tick_backtest import ExecutionConfig
from research.g11_6.p15_continuous_renko import ContinuousRenko
from research.g11_6.p19_p20_validation import MONTHS

class DigestedGzipReader:
    def __init__(self,gzip_file):
        self.f=gzip_file;self.hash=hashlib.sha256()
    def read(self,n=-1):
        b=self.f.read(n)
        self.hash.update(b)
        return b

def process_archive(archive,manifest_path,config,prior=None):
    m=json.loads(Path(manifest_path).read_text())
    month=m["month"]
    start,end=validate_month(month)
    months=[];hashes=[]
    if prior is None:
        engine=ContinuousRenko(config)
    else:
        months=prior["months"].copy()
        hashes=prior["monthly_raw_sha256"].copy()
        engine=ContinuousRenko.resume(config,prior)
        if not months or MONTHS.index(month)!=MONTHS.index(months[-1])+1:
            raise ValueError("cannot skip, repeat, or reorder training months")
    if not months and month!=MONTHS[0]:
        # A pilot can start partway through training, but must not
        # claim complete 2023-2025 account or walk-forward evidence.
        pass
    low=pd.Timestamp(start,tz="UTC").value//1_000_000
    high=pd.Timestamp(end,tz="UTC").value//1_000_000
    count=0;first=last=None
    with gzip.open(archive,"rb") as f:
        reader=DigestedGzipReader(f)
        for chunk in pd.read_csv(reader,chunksize=150000,
                                 usecols=["timestamp","bidPrice","askPrice"]):
            for ms,bid,ask in chunk[["timestamp","bidPrice","askPrice"]].itertuples(index=False,name=None):
                ms=int(ms)
                if not low<=ms<high:
                    raise ValueError("tick outside authenticated training month")
                if first is None:first=ms
                last=ms
                engine.tick(ms,float(bid),float(ask))
                count+=1
        digest=reader.hash.hexdigest()
    if count!=m.get("ticks") or digest!=m.get("raw_sha256"):
        raise ValueError("tick count or authenticated raw SHA256 changed")
    if first!=pd.Timestamp(m["first_tick"]).value//1_000_000 or last!=pd.Timestamp(m["last_tick"]).value//1_000_000:
        raise ValueError("start/end of source tick shard mismatch")
    months.append(month);hashes.append(digest)
    snapshot=engine.snapshot(months,hashes)
    snapshot["first_month_is_training_start"]=(months[0]==MONTHS[0])
    snapshot["complete_training_window"]=months==list(MONTHS)
    snapshot["continuous_simulation"]=True
    snapshot["ready_for_walk_forward"]=False
    return snapshot

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",required=True,type=Path)
    p.add_argument("--manifest",required=True,type=Path)
    p.add_argument("--prior",type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    prior=json.loads(a.prior.read_text()) if a.prior else None
    config=ExecutionConfig(technical_only_no_news=True)
    result=process_archive(a.archive,a.manifest,config,prior)
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    state=result["state"]
    print("P15_CONTINUOUS_MONTH",result["months"][-1],
          "month_count",len(result["months"]),"ticks_verified",
          "cum_signals",state["signals"],"cum_trades",state["trades"],
          "minlot_reject",state["minlot_reject"],
          "total_dd_lock",state["total_locked"])
if __name__=="__main__":main()
