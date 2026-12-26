"""Replicate the six policies on the archived 300-claim climate sample."""
from scripts.policy_study import ROOT,read,stats,decision,POLICIES,BINARY
import json,csv,hashlib,argparse
from pathlib import Path
from collections import Counter

def run(dataset,out):
    import duckdb
    from app.pipeline import verify
    from scripts.fetch_data import SOURCES
    if hashlib.sha256(dataset.read_bytes()).hexdigest()!=SOURCES['climate.parquet'][1]:
        raise ValueError('Unrecognized climate file')
    records=duckdb.connect().execute('SELECT * FROM read_parquet(?)',[str(dataset)]).fetchall()
    idx={str(k):(claim,label,docs) for k,claim,label,docs in records}
    with out.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['claim_id','label','status',*POLICIES])
        w.writeheader()
        for i,orig in enumerate(read(ROOT/'evaluation/upgrade.csv')):
            k=orig['claim_id']
            claim,gold,docs=idx[k]
            passage='\n'.join(' '.join(d['evidence'].split()) for d in docs)
            try:
                parts=verify(claim,mode='passage',passage=passage)['claims']
                status='ok' if len(parts)==1 else 'multiple'
            except ValueError:
                status='rejected'
            pred={m:decision(parts[0],m) if status=='ok' else 'Uncertain' for m in POLICIES}
            w.writerow(dict(claim_id=k,label=['Supported','Refuted','Uncertain'][min(2,gold)],status=status,**pred))
            if i%30==29:
                f.flush()
                print(i+1,flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dataset',type=Path)
    ap.add_argument('--out',type=Path,default=ROOT/'publication')
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    path=args.out/'climate_policies.csv'
    if args.dataset:
        run(args.dataset,path)
    rows=read(path)
    orig=read(ROOT/'evaluation/upgrade.csv')
    assert len(rows)==len(orig)==300
    for r,s in zip(rows,orig):
        assert (r['claim_id'],r['label'],r['status'],r['adaptive'])==(s['claim_id'],s['expected'],s['status'],s['observed']),r
    results={m:stats(rows,m) for m in POLICIES}
    def outcome(r,policy):
        return 'abstain' if r[policy] not in BINARY else ('correct' if r[policy]==r['label'] else 'wrong')
    results['transitions']={m:dict(Counter(outcome(r,m)+'_to_'+outcome(r,'adaptive') for r in rows if r['label'] in BINARY)) for m in POLICIES[:-1]}
    (args.out/'climate_statistics.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
    print('All 300 archived climate outcomes and input statuses match.')
if __name__=='__main__':
    main()
