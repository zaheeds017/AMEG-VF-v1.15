"""Reproduce the LIAR logistic baseline without scikit-learn at runtime."""
import re
import math
import json
import gzip
from collections import Counter
from functools import lru_cache
from app.verification.stance import ROOT


@lru_cache(maxsize=1)
def model():
    return json.loads(gzip.decompress((ROOT / 'models/liar.json.gz').read_bytes()))


def screen(text):
    m = model()
    words = re.findall(r'(?u)\b\w\w+\b',text.lower())
    counts = Counter(words + [a+' '+b for a,b in zip(words,words[1:])])
    hits = []
    for phrase,n in counts.items():
        if phrase in m['terms']:
            idf,coef = m['terms'][phrase]
            hits.append((phrase,(1+math.log(n))*idf,coef))
    length = math.sqrt(sum(x*x for _,x,_ in hits)) or 1
    terms = sorted([(t,round(x*c/length,6)) for t,x,c in hits],key=lambda p:-abs(p[1]))
    score = 1/(1+math.exp(m['bias']+sum(x*c/length for _,x,c in hits)))
    return dict(lower_score=round(score,6) if hits else None, features=len(hits), terms=terms[:5],
                label=('lower' if score>0.5 else 'upper') if hits else 'unscored')
