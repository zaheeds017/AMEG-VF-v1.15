"""Train only on LIAR train. Evaluate text screening and three-way NLI separately."""
import csv
import gzip
import json
import hashlib
import time
import sys
import zipfile
import io
from pathlib import Path
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, classification_report
from app.verification.stance import predict, LABELS,ROOT

OUT = ROOT / "evaluation"
DATA = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"datasets"
def report(name, gold, pred, classes, ids):
    with open(OUT/(name+'.csv'), 'w', newline='',encoding='utf8') as f:
        w=csv.writer(f)
        w.writerow(['id','gold','prediction'])
        w.writerows(zip(ids,gold,pred))
    stats=dict(n=len(pred),accuracy=accuracy_score(gold,pred),
               macro_f1=f1_score(gold,pred,average='macro'),labels=classes,
               confusion=confusion_matrix(gold,pred,labels=classes).tolist(),
               breakdown=classification_report(gold,pred,output_dict=True,zero_division=0))
    print(name,stats['n'], stats['accuracy'], stats['macro_f1'],stats['confusion'],flush=True)
    return stats


def liar():
    splits={}
    digest={}
    with zipfile.ZipFile(DATA/'liar.zip') as z:
        for split in ['train','valid','test']:
            raw=z.read(split+'.tsv')
            digest[split]=hashlib.sha256(raw).hexdigest()
            lines=[r.split('\t')[:3] for r in raw.decode('utf8').split('\n') if r.strip()]
            ids,labels,text=zip(*lines)
            print(split,Counter(labels))
            y=['lower' if l in {'pants-fire','false','barely-true'} else 'upper' for l in labels]
            splits[split]=ids,text,y
    _,text,labels=splits['train']
    v=TfidfVectorizer(ngram_range=(1,2),min_df=3,sublinear_tf=True)
    X=v.fit_transform(text)
    clf=LogisticRegression(C=1.0,solver='liblinear',random_state=42,max_iter=1000).fit(X,labels)
    model=dict(bias=clf.intercept_[0],terms={t:[float(v.idf_[i]),float(clf.coef_[0,i])]
               for t,i in v.vocabulary_.items()})
    (ROOT/'models/liar.json.gz').write_bytes(gzip.compress(json.dumps(model,sort_keys=True).encode(),mtime=0))
    out=dict(sha256=digest,features=len(v.vocabulary_),train=dict(Counter(labels)))
    for split in ['valid','test']:
        ids,docs,y=splits[split]
        preds=clf.predict(v.transform(docs)).tolist()
        out[split]=report('liar_'+split,y,preds,clf.classes_.tolist(),ids)
        out[split]['majority_accuracy']=accuracy_score(y,[Counter(labels).most_common()[0][0]]*len(ids))
        out[split]['exact_train_overlap']=sum(d in set(text) for d in docs)
    (OUT/'liar.json').write_text(json.dumps(out,indent=2))


def snli():
    import duckdb
    path=DATA/'test.parquet'
    rows=duckdb.connect().execute('SELECT premise,hypothesis,label FROM read_parquet(?)',[str(path)]).fetchall()
    selected=[(i,p,h,['supports','neutral','refutes'][l]) for i,(p,h,l) in enumerate(rows) if l>=0]
    ids,ps,hs,gold=zip(*selected)
    pred=[]
    start=time.perf_counter()
    for i in range(0,len(ps),16):
        scores=predict(list(zip(ps[i:i+16],hs[i:i+16])))
        pred.extend(max(a,key=a.get) for a in scores)
        if i%800==0: print(i,round(time.perf_counter()-start,2),flush=True)
    result=report('snli_test',gold,pred,list(LABELS),ids)
    result.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),skipped=len(rows)-len(pred))
    (OUT/'snli.json').write_text(json.dumps(result,indent=2))


if __name__=='__main__':
    liar()
    snli()
