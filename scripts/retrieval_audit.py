"""Retrieve one annotated answer per eligible development record from a shared pool."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from app.ranking import vectors, rank_scores, words
from scripts.field_eval import passages, SHA


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dev',type=Path)
    parser.add_argument('--out',type=Path,default=Path('evaluation/retrieval.csv'))
    args=parser.parse_args()
    data=args.dev.read_bytes()
    if hashlib.sha256(data).hexdigest()!=SHA:
        raise ValueError('Unexpected AVeriTeC development file')
    records=json.loads(data)
    examples=[(i,r['claim'],p[0]) for i,r in enumerate(records) if (p:=passages(r))]
    candidates=list(dict.fromkeys(e[2] for e in examples))
    print(len(records),len(examples),len(candidates),flush=True)
    terms=list(map(words,candidates))
    pool=vectors(candidates)
    queries=vectors([e[1] for e in examples])
    rows=[]
    for (i,claim,answer),q in zip(examples,queries):
        scores=rank_scores(words(claim),terms,pool @ q)
        target=candidates.index(answer)
        # Average rank over exact ties avoids privileging any candidate order.
        rows.append(dict(record=i,**{k:float(1+(v>v[target]).sum()+((v==v[target]).sum()-1)/2)
                                     for k,v in scores.items()}))
    with args.out.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for k in scores:
        ranks=np.array([r[k] for r in rows])
        print(k,'rank 1',sum(ranks==1),'top 5',sum(ranks<=5),'MRR',np.mean(1/ranks))


if __name__=='__main__':
    main()
