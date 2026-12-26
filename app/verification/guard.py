"""Conservative context checks and explicit exact count comparison."""
import re
import unicodedata

NUMBER_WORDS='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()
NUM={w:str(i) for i,w in enumerate(NUMBER_WORDS)}
NUM_RE=r'(?:\d+(?:,\d{3})*|'+'|'.join(NUM)+')'
APPROX=re.compile(r'\b(at least|over|more than|fewer than|less than|up to|nearly|around|about|approximately|almost|roughly|between|could|might|may|if|estimated|not|never)\b',re.I)
DATES=re.compile(r'\b(?:1[89]|20)\d{2}\b')
MONTHS=set('january february march april may june july august september october november december'.split())
GENERIC=set('the this these those it a an no all he she they we new what reports according in on at for by to some during since his her its there is are said scientists climate global studies research more human carbon people when one numbers'.split())
GENERIC.update(MONTHS)


def canonical(s):
    s=unicodedata.normalize('NFKD',s).casefold()
    return ' '.join(re.findall(r'[a-z0-9]+', ''.join(x for x in s if not unicodedata.combining(x))))


def numbers(s):
    return {NUM.get(x,x) for x in re.findall(r'\b(?:\d+(?:\.\d+)?|[a-z]+)\b',s.lower().replace(',',''))
            if x in NUM or x[0].isdigit()}


def context(claim,passage):
    a=set(DATES.findall(claim))
    b=set(DATES.findall(passage))
    if a and b and not a&b:
        return 'The years refer to different periods.'
    m=set(canonical(claim).split()) & MONTHS
    n=set(canonical(passage).split()) & MONTHS
    if m and n and not m&n:
        return 'The months differ. Check whether the events match.'
    names={w.lower() for w in re.findall(r'\b[A-Z][a-zA-Z]{2,}\b',claim)}-GENERIC
    other={w.lower() for w in re.findall(r'\b[A-Z][a-zA-Z]{2,}\b',passage)}-GENERIC
    if names and other and names.isdisjoint(canonical(passage).split()) and other.isdisjoint(canonical(claim).split()):
        return 'Named subjects differ. This may concern another entity.'
    return ''


def exact_count(claim,passage):
    """Only affirmative, simple subject-has-count statements with an aligned noun."""
    cl=claim.lower().strip().rstrip('.!')
    p=passage.lower().strip().rstrip('.!')
    cl=re.sub(r'^(?:the|our) ','',cl)
    p=re.sub(r'^(?:the|our) ','',p)
    m=re.fullmatch(r'([a-z][a-z -]{0,48}) (?:has|have|contains?) (?:exactly )?('+NUM_RE+r') ([a-z]{3,})',cl)
    if not m or APPROX.search(cl):
        return None
    name,amount,noun=m.groups()
    if not p.startswith(name+' ') or not re.match(re.escape(name)+r' (?:has|have|contains?) ',p):
        return None
    prefix=re.split(r'\.\s+',p,maxsplit=1)[0]
    if APPROX.search(prefix) or re.search(r'\b(?:or|except|excluding|including|plus|additional|another)\b',prefix):
        return None
    noun=noun.rstrip('s')
    segment=prefix[len(name)+1:]
    hit=re.findall(r'(?:^|,\s*| and |(?:has|have|contains?) )(?:exactly )?('+NUM_RE+r') '+re.escape(noun)+r's?\b(?=\s*(?:$|,|and ))',segment)
    if len(hit)!=1 or len(re.findall(r'\b'+NUM_RE+' '+re.escape(noun)+r's?\b',segment))!=1:
        return None
    a=NUM.get(amount,amount).replace(',','')
    b=NUM.get(hit[0],hit[0]).replace(',','')
    if a!=b:
        return f'Count mismatch for {name} ({noun}): claim {a}, passage {b}.'
    return None


def decide_pair(claim,e,probs,threshold):
    label=max(probs,key=probs.get)
    p=e['text']
    warning=context(claim,p)
    if warning:
        return 'neutral',warning
    mismatch=exact_count(claim,p)
    if mismatch:
        return 'refutes',mismatch
    if e['similarity']<.60 and e['relevance']<.55:
        return 'neutral','The semantic match is too weak for a decision.'
    if label=='supports' and numbers(claim)-numbers(p):
        return 'neutral','A quantity or year in the claim is missing from the passage.'
    if label=='supports' and re.search(r'\b(?:rumou?r|alleged|reportedly|unconfirmed|might|possibly)\b',p,re.I):
        return 'neutral','The source hedges this claim. Independent confirmation is needed.'
    if probs[label]<threshold:
        return 'neutral','No directional score cleared the threshold.'
    if label=='neutral':
        return 'neutral','The passage gives context without resolving the claim.'
    return label,'The inference model found '+('agreement.' if label=='supports' else 'a contradiction.')
