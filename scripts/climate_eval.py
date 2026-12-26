"""Fixed CLIMATE-FEVER sample. Report both decision coverage and selective error."""
from pathlib import Path
import json,csv,random,hashlib,sys,duckdb
from app.pipeline import verify
from app.verification.stance import ROOT

path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'datasets/climate.parquet'
out=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'evaluation/climate_v3'
assert hashlib.sha256(path.read_bytes()).hexdigest()=='35a53b07a01714a097ee65acfd19b51cf0d5d03554add81970fa8116554951b0'
raw=duckdb.connect().execute("SELECT * FROM read_parquet(?) ORDER BY claim_id",[str(path)]).fetchall()
selected=random.Random(2026).sample(raw,200)
if '--final' in sys.argv:
    seen={r[0] for r in selected}
    selected=random.Random(301).sample([r for r in raw if r[0] not in seen],300)
rows=[]
classes=['Supported','Refuted','Uncertain']
for i,(cid,claim,label,docs) in enumerate(selected):
    gold=classes[min(2,label)]
    try:
        r=verify(claim,mode='passage',passage='\n'.join(' '.join(d['evidence'].split()) for d in docs))
        pred=r['claims'][0]['verdict'] if len(r['claims'])==1 else 'Uncertain'
        status='ok' if len(r['claims'])==1 else 'multiple'
    except ValueError:
        pred='Uncertain'
        status='rejected'
    rows.append([cid,label,gold,pred,status])
    if i%50==49:print(i+1,flush=True)
with out.with_suffix('.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['claim_id','original_label','expected','observed','status'])
    w.writerows(rows)
d=[r for r in rows if r[3]!='Uncertain']
result=dict(n=len(rows),correct=sum(r[2]==r[3] for r in rows),decisions=len(d),wrong_decisions=sum(r[2]!=r[3] for r in d),
            statuses={t:sum(r[4]==t for r in rows) for t in ('ok','multiple','rejected')},
            classes=classes,confusion=[[sum(r[2]==a and r[3]==b for r in rows) for b in classes] for a in classes])
print(result)
out.with_suffix('.json').write_text(json.dumps(result,indent=2))
