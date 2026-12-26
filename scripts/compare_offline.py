"""Compare three local rules on exactly the same AVeriTeC passages."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from app.pipeline import verify, decide
from app.verification import offline
from scripts.field_eval import SHA, passages
from scripts.policy_study import stats

ENGINES = ('minilm','deberta','consensus')


def replay(claims):
    outcomes = {engine:set() for engine in ENGINES}
    for row in claims:
        outcomes['minilm'].add(row['verdict'])
        items = row['evidence']
        scores = offline.predict([(e['text'],row['claim']) for e in items])
        for engine in ENGINES[1:]:
            pairs = [e.copy() for e in items]
            for e, score in zip(pairs,scores):
                offline.classify(row['claim'],e,score,engine)
            label = decide(pairs)[0]
            if engine=='consensus' and offline.conflicting(pairs):
                label='Uncertain'
            outcomes[engine].add(label)
    return {k:next(iter(v)) if len(v)==1 else 'Uncertain' for k,v in outcomes.items()}


def compare(records,path):
    rows=[]
    with path.open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=['dev_id','label',*ENGINES])
        writer.writeheader()
        for i,label,claims in records:
            row=dict(dev_id=i,label=label,**replay(claims))
            rows.append(row)
            writer.writerow(row)
            if len(rows)%25==0:
                f.flush()
                print(len(rows),flush=True)
    results={k:stats(rows,k) for k in ENGINES}
    path.with_suffix('.json').write_text(json.dumps(results,indent=2)+'\n')
    for k,v in results.items():
        print(k,v['correct'],v['wrong'],v['coverage'],v['accuracy'],v['ambiguous_called'])


def records(path):
    buf=path.read_bytes()
    if hashlib.sha256(buf).hexdigest()!=SHA:
        raise ValueError('AVeriTeC checksum mismatch')
    for i, item in enumerate(json.loads(buf)):
        result=verify(item['claim'],mode='passage',passage='\n'.join(passages(item)))
        yield i,item['label'],result['claims']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dev',type=Path)
    parser.add_argument('--out',type=Path,default=Path('evaluation/offline.csv'))
    args=parser.parse_args()
    compare(records(args.dev),args.out)
