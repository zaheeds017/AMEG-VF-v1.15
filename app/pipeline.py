"""Claim extraction, lexical retrieval, NLI, guarded decisions and graph export."""
import re
import time
from app.collectors.discover import discover,related
from app.verification.guard import decide_pair,canonical
from urllib.parse import urlsplit
from collections import Counter
from app.screening import screen
from app.verification import offline
from app.verification.review import apply_review, DEFAULTS
from app.verification.semantic import similarities
from app.verification.stance import predict
from app.collectors.sources import collect, STORE, identity

STOP = set("a an the on in of for to from with and over by as it this that its has have having had is was are were does do did no not never only all some any than there our their at about being be been very which into his her we they one two three four five six seven eight nine ten zero".split())
SUBJECTS = list(dict.fromkeys(r['subject'].lower() for r in STORE if r['origin']=='snapshot'))
COUNTRIES = sorted([canonical(r['subject']) for r in STORE if r['origin']=='geography'],key=len,reverse=True)
TOPICS = {s:re.compile(r'\b'+re.escape(s)+r'\b') for s in SUBJECTS}

NORMAL = {'moons':'moon','planets':'planet','rings':'ring','largest':'biggest','smallest':'smallest',
          'nearest':'closest','stars':'star','satellites':'satellite','collins':'collins','volcanoes':'volcano',
          'hotter':'hot','hottest':'hot','orbiting':'orbit','orbits':'orbit','launched':'launch',
          'first':'ordinal','second':'ordinal','third':'ordinal','fourth':'ordinal','fifth':'ordinal',
          'sixth':'ordinal','seventh':'ordinal','eighth':'ordinal','ninth':'ordinal','earths':'earth'}


def words(s):
    return {NORMAL.get(w,w) for w in canonical(s).split() if w not in STOP and len(w)>1}


def claims(s):
    s=re.sub(r'\b((?:[A-Z]\.){2,}|Dr\.|Mr\.|Mrs\.|Ms\.|St\.)',lambda m:m[0].replace('.','∯'),s.strip())
    rows=[x.replace('∯','.').strip() for x in re.split(r'(?<=[.!?])\s+|[\n;]+',s) if x.strip()]
    if not 1<=len(rows)<=8 or any(len(r)>500 for r in rows):
        raise ValueError('Enter 1–8 statements of at most 500 characters each.')
    return rows


def retrieve(claim,records):
    terms=words(claim)
    normalized=' '+canonical(claim)+' '
    matches=[]
    seen=set()
    entities=sorted((s for s,p in TOPICS.items() if p.search(claim.lower())),
                    key=lambda s:claim.lower().index(s))
    nation=next((s for s in COUNTRIES if ' '+s+' ' in normalized),None) if 'capital' in terms else None
    for rec in records:
        if rec['origin']=='geography':
            if not nation or canonical(rec['subject'])!=nation:
                continue
        if rec['origin']=='snapshot' and entities and rec['subject'].lower()!=entities[0]:
            continue
        key=' '.join(rec['text'].lower().split())
        if key in seen:
            continue
        seen.add(key)
        passage=words(key)
        common=passage & terms
        recall=len(common)/max(1,len(terms))
        selected=rec['origin'] in {'passage','bundle','wikipedia','discovery'}
        if not selected and (len(common)<2 or recall<.42):
            continue
        specificity=len(common)/max(1,len(passage))
        rank=.85*recall+.15*specificity
        matches.append(dict(rec,overlap=sorted(common),relevance=round(rank,4)))
    matches.sort(key=lambda x:-x['relevance'])
    if nation:
        entities.append(nation)
    shortlist=matches[:14]
    for candidate,sim in zip(shortlist,similarities(claim,shortlist)):
        candidate['similarity']=sim
        candidate['rank']=round(.4*candidate['relevance']+.6*sim,4)
    matches=[r for r in shortlist if (len(r['overlap'])>=2 and r['relevance']>=.19) or r['similarity']>=.72]
    matches.sort(key=lambda x:-x['rank'])
    if matches:
        matches=[e for e in matches if e['origin'] in {'passage','bundle'} or e['rank']>=.80*matches[0]['rank']]
    return entities,matches[:6]


def decide(items):
    stances={e['stance'] for e in items if e['stance']!='neutral'}
    if len(stances)==2:
        return "Uncertain","Sources conflict. Review both directions before drawing a conclusion."
    if not stances:
        return "Uncertain",("No passage passed the relevance filter." if not items else
                            "The matched material is neutral or the model margin is insufficient.")
    if 'supports' in stances:
        return 'Supported','At least one matched passage supports the statement and none passed the refutation threshold.'
    return 'Refuted','At least one matched passage contradicts the statement and none passed the support threshold.'


def verify(text,mode='library',url='',passage='',image_info=None,input_url='',references=None,strict=False,
           reviewer='local',cloud_consent=False,engine='minilm'):
    start=time.perf_counter()
    parts=claims(text)
    if engine not in ('minilm','deberta','consensus'):
        raise ValueError('Unknown local engine.')
    if engine != 'minilm' and not offline.installed():
        raise ValueError('Run python model_setup.py --extended to enable DeBERTa.')
    if reviewer != 'local':
        if reviewer not in DEFAULTS or not cloud_consent:
            raise ValueError('Select a valid reviewer and consent to sharing the claim and evidence.')
        if len(parts) > 3:
            raise ValueError('Cloud review accepts at most three statements per check.')
    refs=references or []
    links=[]
    telemetry={'requests':[], 'queries':[]}
    if mode=='discover':
        extra,links,telemetry=discover(parts)
        records=STORE+extra
    elif mode=='bundle':
        if not 1<=len(refs)<=6:
            raise ValueError('Provide one to six references.')
        records=[]
        for index,ref in enumerate(refs):
            addr=ref.get('url','').strip()
            if addr:
                identity(addr)
            excerpt=ref['text'].strip()
            if not excerpt:
                raise ValueError('Each reference needs an excerpt.')
            records.append(dict(id=f'ref-{index+1}',subject='',text=excerpt,url=addr,
                        source=urlsplit(addr).hostname or 'User supplied',origin='bundle',date=ref.get('date','')))
    else:
        records=collect(mode,url.strip(),passage)
        if mode=='wikipedia':
            telemetry['requests'].append(dict(provider='Wikipedia introduction',status='ok',items=len(records)))

    if input_url:
        origin=identity(input_url)
        records=[r for r in records if not r['url'] or identity(r['url'])!=origin]
        links=[r for r in links if identity(r['url'])!=origin]
        if not records:
            raise ValueError('Pick independent evidence. The claim page cannot serve as its own source.')
    rows=[]
    nodes={'input':dict(id='input',kind='image' if image_info else 'text',label='Input')}
    if input_url:
        nodes['input'].update(kind='url',url=input_url)
    edges=[]
    def link(a,b,relation):
        edges.append(dict(source=a,target=b,relation=relation))
    for idx,claim in enumerate(parts,1):
        cid=f'c{idx}'
        entities,items=retrieve(claim,records)
        if claim.endswith('?'):
            items=[]
        nodes[cid]=dict(id=cid,kind='claim',label=claim)
        link('input',cid,'contains')
        for name in entities:
            k='entity:'+name
            nodes[k]=dict(id=k,kind='entity',label=name)
            link(cid,k,'mentions')
        pairs=[(e['text'],claim) for e in items]
        second=offline.predict(pairs) if engine!='minilm' else []
        for j,(e,probs) in enumerate(zip(items,predict(pairs))):
            label=max(probs,key=probs.get)
            threshold=.80 if e['relevance']>=.65 else .92
            if e['relevance']<.40:
                threshold=.97
            stance,note=decide_pair(claim,e,probs,threshold)
            e.update(scores=probs,threshold=threshold,stance=stance,raw_stance=label,explanation=note)
            if mode in {'bundle','passage'} and not e['url'] and canonical(claim)==canonical(e['text']):
                e.update(stance='neutral',explanation='Unattributed repetition of the input is insufficient evidence.')
            if second:
                offline.classify(claim,e,second[j],engine)
            k=e['id']
            src='source:'+(e['url'] or e['source'])
            if k not in nodes:
                nodes[k]=dict(id=k,kind='passage',label=e['text'])
                nodes[src]=dict(id=src,kind='source',label=e['source'],url=e['url'])
                link(src,k,'provides')
            link(k,cid,e['stance'])
        verdict,reason=decide(items)
        conflict={e['stance'] for e in items} >= {'supports','refutes'}
        if engine=='consensus' and offline.conflicting(items):
            conflict=True
            verdict,reason='Uncertain','Local models or passages conflict. Check the cited excerpts.'
        domains=offline.distinct_sources(items, identity)
        strength=('conflict' if conflict else 'insufficient' if verdict=='Uncertain' else
                  'multiple domains' if len(domains)>1 else 'single domain' if domains else 'uncited')
        if strict and len(domains)<2 and verdict!='Uncertain':
            verdict,reason='Uncertain','Strict mode requires matching evidence from two different cited domains.'
        if claim.endswith('?'):
            reason='A question needs to be rewritten as a factual statement.'
        nodes[cid+'v']=dict(id=cid+'v',kind='verdict',label=verdict)
        link(cid,cid+'v','result')
        rows.append(dict(id=cid,claim=claim,verdict=verdict,reason=reason,entities=entities,
                         related=related(claim,links),domains=sorted(domains),
                         screening=screen(claim),evidence=items,evidence_basis=strength,
                         directional_count=sum(e['stance']!='neutral' for e in items)))
    for row in rows:
        row['local_verdict']=row['verdict']
    if reviewer != 'local':
        apply_review(rows,reviewer,telemetry['requests'])
    for row in rows:
        nodes[row['id']+'v']['label']=row['verdict']
    counts=Counter(r['verdict'] for r in rows)
    summary={k:counts[k] for k in ('Supported','Refuted','Uncertain')}
    summary['coverage']=round(1-counts['Uncertain']/len(rows),4)
    return dict(claims=rows,input_url=input_url,mode=mode,external_requests=len(telemetry['requests']),image=image_info,
                version='4.0',engine=engine,reviewer=reviewer,summary=summary,strict=strict,telemetry=telemetry,
                graph=dict(nodes=list(nodes.values()),edges=edges),
                elapsed_ms=round(1000*(time.perf_counter()-start),2))
