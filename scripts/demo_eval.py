"""Development examples are illustrative, not an independent news benchmark."""
import json
import csv
import platform
from collections import Counter
from statistics import median,mean
from app.pipeline import verify
from app.verification.stance import ROOT

path=ROOT/'evaluation'
rows=[]
traces=[]
for line in (path/'cases.tsv').read_text().splitlines():
    gold,text=line.split('\t')
    r=verify(text)
    c=r['claims'][0]
    rows.append([text,gold,c['verdict'],r['elapsed_ms'],c['directional_count']])
    traces.append(r)
with open(path/'demo.csv','w',newline='',encoding='utf8') as f:
    writer=csv.writer(f)
    writer.writerow(['claim','expected','observed','ms','directional'])
    writer.writerows(rows)
(path/'traces.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in traces))
latencies=[r[3] for r in rows]
counts=Counter(r[2] for r in rows)
decided=[r for r in rows if r[2]!='Uncertain']
result=dict(n=len(rows),decided=len(decided),counts=counts,correct=sum(r[1]==r[2] for r in rows),
            correct_decided=sum(r[1]==r[2] for r in decided),first_ms=latencies[0],
            subsequent_median_ms=median(latencies[1:]),mean_ms=mean(latencies),
            python=platform.python_version(),system=platform.system(),machine=platform.machine())
(path/'demo.json').write_text(json.dumps(result,indent=2))
print(result)
