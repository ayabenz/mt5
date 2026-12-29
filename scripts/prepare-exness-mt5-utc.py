import csv, zipfile, argparse, datetime as dt, re, hashlib, json, io, decimal
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--zip',required=True);p.add_argument('--output',required=True);p.add_argument('--report',required=True);p.add_argument('--month',required=True)
p.add_argument('--after-utc',default=None,help='Exclusive UTC cutoff for append-only historical backfill')
p.add_argument('--only-days',default='',help='Comma separated exact UTC YYYY-MM-DD days, for repairing missing full days only')
a=p.parse_args()
only_days=set(a.only_days.split(',')) if a.only_days else set()
if any(not re.fullmatch(r'2025-07-(?:0[1-9]|[12][0-9]|3[01])',d) for d in only_days):
    raise ValueError('only-days permits July 2025 UTC only')
if only_days and (a.month!='202507' or a.after_utc): raise ValueError('only-days incompatible with month/cutoff')
cutoff=dt.datetime.fromisoformat(a.after_utc.replace('Z','+00:00')) if a.after_utc else None
if cutoff and cutoff.utcoffset()!=dt.timedelta(0): raise ValueError('backfill cutoff must be UTC')
if not re.fullmatch(r'202[56](0[1-9]|1[0-2])',a.month): raise ValueError('month')
count=0; previous=None; first=None; last=None; precision=0; regressions=0
rows=[]
with zipfile.ZipFile(a.zip) as z:
    members=[n for n in z.namelist() if n.lower().endswith('.csv') and not n.endswith('/')]
    if len(members)!=1: raise ValueError('expected one CSV')
    with z.open(members[0]) as raw, io.TextIOWrapper(raw,encoding='utf-8-sig',newline='') as f, open(a.output,'w',encoding='ascii',newline='') as out:
        reader=csv.DictReader(f); writer=csv.writer(out,lineterminator='\n')
        if reader.fieldnames!=['Exness','Symbol','Timestamp','Bid','Ask']: raise ValueError('unexpected header')
        writer.writerow(['utc_timestamp_msc','bid','ask','source_volume'])
        for row in reader:
            if row['Symbol']!='XAUUSDm': raise ValueError('unexpected symbol')
            ts=row['Timestamp'].strip()
            # Accept explicit UTC/offset only; never guess timezone.
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?(?:Z|[+-]\d{2}:\d{2})',ts):
                t=dt.datetime.fromisoformat(ts.replace('Z','+00:00'))
            else: raise ValueError('unsupported or timezone-naive timestamp pattern: '+re.sub(r'\d','0',ts))
            t=t.astimezone(dt.timezone.utc)
            if t.strftime('%Y%m')!=a.month: continue
            if only_days and t.strftime('%Y-%m-%d') not in only_days: continue
            if cutoff and t<=cutoff: continue
            if previous is not None and t<previous: regressions+=1
            bid,ask=decimal.Decimal(row['Bid']),decimal.Decimal(row['Ask'])
            if not bid.is_finite() or not ask.is_finite() or bid<=0 or ask<bid: raise ValueError('invalid quote')
            precision=max(precision,-bid.as_tuple().exponent,-ask.as_tuple().exponent)
            rows.append((t.strftime('%Y.%m.%d %H:%M:%S.')+f'{t.microsecond//1000:03d}',str(bid),str(ask),'0'))
            if first is None: first=t
            last=t;previous=t;count+=1
        # Stable sort preserves source order among identical timestamps.
        if regressions: rows.sort(key=lambda row: row[0])
        writer.writerows(rows)
if not count: raise ValueError('no ticks for selected month')
first=dt.datetime.strptime(rows[0][0],'%Y.%m.%d %H:%M:%S.%f').replace(tzinfo=dt.timezone.utc)
last=dt.datetime.strptime(rows[-1][0],'%Y.%m.%d %H:%M:%S.%f').replace(tzinfo=dt.timezone.utc)
with open(a.zip,'rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
Path(a.report).write_text(json.dumps(dict(month=a.month,ticks=count,first_utc=first.isoformat(),last_utc=last.isoformat(),source_sha256=sha,after_utc=a.after_utc,only_days=sorted(only_days),price_decimal_places=precision,timestamp_regressions=regressions,stable_sort_applied=bool(regressions))),encoding='utf-8')
