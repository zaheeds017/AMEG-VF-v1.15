"""Recalculate conditional accuracy, coverage and paired changes from the saved outputs."""
from collections import Counter
from pathlib import Path
import csv
import json
from scripts.policy_study import interval

BASE = Path(__file__).resolve().parents[1]/'evaluation'
ENGINES = ('minilm','deberta','consensus')
PATHS = ('en_auto','es_auto','hi_auto','hi_fixed','hi_ocr')
BINARY = {'Supported','Refuted'}
LATIN_HINDI = {223,288,2057}  # XNLI Hindi hypotheses without Devanagari characters.


def rows(name):
    with (BASE/(name+'.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def metrics(entries,engine):
    eligible=[x for x in entries if x['label'] in BINARY]
    decided=[x for x in eligible if x[engine] in BINARY]
    n,d=len(eligible),len(decided)
    k=sum(x[engine]==x['label'] for x in decided)
    return dict(eligible=n,decisions=d,correct=k,wrong=d-k,withheld=n-d,
                coverage=d/n,accuracy=k/d if d else None,correct_share=k/n,
                accuracy_interval=interval(k,d),coverage_interval=interval(d,n),
                other=len(entries)-n,other_decided=sum(x['label'] not in BINARY and x[engine] in BINARY for x in entries))


def transitions(x,y,engine):
    ans=Counter()
    lookup={e['row']:e for e in y}
    def state(a):
        if a[engine] not in BINARY:
            return 'open'
        return 'correct' if a['label']==a[engine] else 'wrong'
    for a in x:
        b=lookup[a['row']]
        assert a['label']==b['label']
        if a['label'] in BINARY:
            ans[state(a)+'_to_'+state(b)]+=1
    return dict(sorted(ans.items()))


def summarize():
    news=rows('offline')
    assert len(set(x['dev_id'] for x in news))==len(news)==500
    result={'news':{e:metrics(news,e) for e in ENGINES}}
    for engine,m in result['news'].items():
        ref=json.loads((BASE/'offline.json').read_text())[engine]
        assert all(ref[k]==m[k] for k in ['decisions','correct','wrong','accuracy','coverage'])
    result['shared_errors']=[int(x['dev_id']) for x in news if x['label'] in BINARY
                            and x['consensus'] in BINARY and x['label']!=x['consensus']]
    ranks=rows('retrieval')
    assert len(ranks)==len({x['record'] for x in ranks})==500
    result['retrieval']={model:{'first':sum(float(x[model])==1 for x in ranks),
                                    'top5':sum(float(x[model])<=5 for x in ranks)}
                         for model in ('lexical','semantic','hybrid')}
    result['first_rank']={'both':sum(float(x['semantic'])==float(x['hybrid'])==1 for x in ranks),
        'hybrid_only':sum(float(x['semantic'])!=1 and float(x['hybrid'])==1 for x in ranks),
        'semantic_only':sum(float(x['semantic'])==1 and float(x['hybrid'])!=1 for x in ranks)}
    paired=rows('paired_inputs')
    assert len(paired)==450
    groups={k:[x for x in paired if x['route']==k] for k in PATHS}
    for k,g in groups.items():
        assert len(g)==len(set(x['row'] for x in g))==90
        assert sorted(Counter(x['label'] for x in g).values())==[30,30,30]
        assert set(x['label'] for x in g)==BINARY|{'Uncertain'}
        assert all(x[e] in BINARY|{'Uncertain'} for x in g for e in ENGINES)
        assert all(x['status']=='ok' or all(x[e]=='Uncertain' for e in ENGINES) for x in g)
        code={'en':'eng_Latn','es':'spa_Latn','hi':'hin_Deva'}[k[:2]]
        result[k]={e:metrics(g,e) for e in ENGINES}
        result[k]['status']=dict(Counter(x['status'] for x in g))
        if k.endswith('_auto'):
            result[k]['matching_code']=sum(x['input_language']==code for x in g)
    hi=groups['hi_ocr']
    baseline={x['row']:x for x in groups['hi_fixed']}
    result['lost_after_ocr']={e:[int(x['row']) for x in hi
                                  if x['label'] in BINARY and baseline[x['row']][e]==x['label']
                                  and x[e]!=x['label']] for e in ENGINES}
    result['ocr_exact']=sum(x['ocr_exact']=='1' for x in hi)
    result['ocr_devanagari_exact']=sum(x['ocr_exact']=='1' and int(x['row']) not in LATIN_HINDI for x in hi)
    result['hi_devanagari_detected']=sum(x['input_language']=='hin_Deva' and int(x['row']) not in LATIN_HINDI for x in groups['hi_auto'])
    for a,b in [('en_auto','hi_auto'),('en_auto','es_auto'),('hi_fixed','hi_ocr'),('hi_fixed','hi_auto')]:
        result[a+'_'+b]={e:transitions(groups[a],groups[b],e) for e in ENGINES}
    return result


if __name__=='__main__':
    report=summarize()
    (BASE/'judge_audit.json').write_text(json.dumps(report,indent=2)+'\n')
    for key in ('news',*PATHS):
        print(key,*[tuple(report[key][k][x] for x in ('correct','decisions','other_decided')) for k in ENGINES])
