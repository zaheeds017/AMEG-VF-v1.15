"""Post hoc policy comparison on the frozen AVeriTeC development replay."""
from pathlib import Path
import argparse, hashlib, json, csv, math
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'evaluation/field/claims.csv'
BINARY={'Refuted','Supported'}
POLICIES=('raw','guards','fixed80','fixed92','fixed97','adaptive')

def interval(k,n):
    if not n:
        return None
    z=1.959964
    p=k/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    half=z*math.sqrt((p*(1-p)+z*z/(4*n))/n)/(1+z*z/n)
    return [round(max(0,center-half),6),round(min(1,center+half),6)]

def read(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def decision(part,method):
    from app.pipeline import decide
    from app.verification.guard import decide_pair,canonical
    evidence=[]
    for e in part['evidence']:
        if method=='raw':
            stance=e['raw_stance']
        else:
            value={'guards':0.,'fixed80':.8,'fixed92':.92,'fixed97':.97,'adaptive':e['threshold']}[method]
            stance=decide_pair(part['claim'],e,e['scores'],value)[0]
        if canonical(part['claim'])==canonical(e['text']):
            stance='neutral'
        evidence.append({'stance':stance})
    return decide(evidence)[0]

def predict(path,dst):
    from scripts.field_eval import SHA,passages
    from app.pipeline import verify
    buf=path.read_bytes()
    if hashlib.sha256(buf).hexdigest()!=SHA:
        raise ValueError('AVeriTeC checksum mismatch')
    with dst.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['dev_id','label','parts','pairs',*POLICIES])
        writer.writeheader()
        for i,item in enumerate(json.loads(buf)):
            parts=verify(item['claim'],mode='passage',passage='\n'.join(passages(item)))['claims']
            r=dict(dev_id=i,parts=len(parts),pairs=sum(len(p['evidence']) for p in parts))
            for method in POLICIES:
                outcomes={decision(part,method) for part in parts}
                r[method]=outcomes.pop() if len(outcomes)==1 else 'Uncertain'
            r['label']=item['label']
            writer.writerow(r)
            if i%50==49:
                print(i+1,flush=True)
                f.flush()

def stats(rows,method):
    binary=[r for r in rows if r['label'] in BINARY]
    decisions=[r for r in binary if r[method] in BINARY]
    n=len(binary)
    d=len(decisions)
    k=sum(r['label']==r[method] for r in decisions)
    return dict(n=n,decisions=d,correct=k,wrong=d-k,coverage=d/n,accuracy=k/d if d else None,
        yield_correct=k/n,coverage_wilson=interval(d,n),accuracy_wilson=interval(k,d),
        ambiguous_called=sum(r[method] in BINARY and r['label'] not in BINARY for r in rows),
        by_label={lab:dict(Counter(r[method] for r in rows if r['label']==lab)) for lab in sorted(BINARY)})

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dev',type=Path,help='If set, rerun the models on the verified development JSON.')
    ap.add_argument('--out',type=Path,default=ROOT/'publication')
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    pred=args.out/'policies.csv'
    if args.dev:
        predict(args.dev,pred)
    rows=read(pred)
    source=read(SOURCE)
    if len(rows)!=500 or len(source)!=500:
        raise ValueError('Incomplete output')
    for i,r in enumerate(rows):
        if (str(i),r['label'],r['adaptive'],r['parts'],r['pairs']) != tuple(source[i][k] for k in ('dev_id','reference','passage','passage_parts','passage_pairs')):
            raise ValueError(f'Different result in row {i}. Keep runs separate and inspect package versions.')
    results={name:stats(rows,name) for name in POLICIES}
    results['single_part']=stats([r for r in rows if r['parts']=='1'],'adaptive')
    results['transitions']={}
    def outcome(r,policy):
        return 'abstain' if r[policy] not in BINARY else ('correct' if r[policy]==r['label'] else 'wrong')
    for m in POLICIES[:-1]:
        results['transitions'][m]=dict(Counter(outcome(r,m)+'_to_'+outcome(r,'adaptive') for r in rows if r['label'] in BINARY))
    (args.out/'statistics.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
    print('All 500 frozen outcomes, segment and pair counts match.')
if __name__=='__main__':
    main()
