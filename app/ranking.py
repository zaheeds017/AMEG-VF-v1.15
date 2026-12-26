"""Transient search over a reviewer's document. No shared text index."""
import numpy as np
from .pipeline import words
from .verification.semantic import embed


def vectors(texts):
    return np.vstack([embed(texts[i:i+12]) for i in range(0,len(texts),12)])


def rank_scores(query, terms, cosines):
    common = np.array([len(query & t) for t in terms])
    lexical = common * (.85/max(1,len(query)) + .15/np.array([max(1,len(t)) for t in terms]))
    semantic = np.clip(cosines,-1,1)
    return {'lexical':lexical,'semantic':semantic,'hybrid':.4*lexical+.6*semantic}


def search(claim, passages):
    text = [claim]+passages
    vec = vectors(text)
    scores = rank_scores(words(claim), list(map(words,passages)), vec[1:] @ vec[0])
    return [dict(index=int(i), **{k:round(float(v[i]),4) for k,v in scores.items()})
            for i in np.argsort(-scores['hybrid'],kind='stable')[:6]]
