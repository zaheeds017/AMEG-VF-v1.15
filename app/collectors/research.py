"""User-requested leads from fixed provider endpoints. Search hits never vote."""
import base64
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import io
import os
import re
import httpx
from dotenv import dotenv_values
from .sources import check_url
from .discover import AGENT,keywords
from ..verification.stance import ROOT

KEYS={'factcheck':'GOOGLE_FACTCHECK_API_KEY','brave':'BRAVE_SEARCH_API_KEY','vision':'GOOGLE_VISION_API_KEY'}
NAMES={'factcheck':'Google Fact Check','brave':'Brave Search','gdelt':'GDELT','wikidata':'Wikidata'}


def key(name):
    var=KEYS[name]
    return (os.getenv(var) or dotenv_values(ROOT/'.env',interpolate=False).get(var) or '').strip()


def enabled():
    return {name:bool(key(name)) for name in KEYS}


def lead(source,url,title,date='',note=''):
    check_url(url)
    clean=lambda t:unescape(re.sub('<[^>]*>','',str(t or '')))[:380]
    return dict(source=clean(source),title=clean(title),date=clean(date)[:20],url=url,note=clean(note))


def lookup(client,provider,text):
    query=' '.join(keywords(text)[:6])
    if not query:
        return []
    if provider=='gdelt':
        res=client.get('https://api.gdeltproject.org/api/v2/doc/doc',params={
            'query':query,'mode':'artlist','format':'json','maxrecords':10,'timespan':'3months'})
        rows=res.raise_for_status().json().get('articles') or []
        args=[(x.get('domain','GDELT'),x['url'],x['title'],x.get('seendate','')[:8]) for x in rows]
    elif provider=='wikidata':
        topic=re.search(r'\b[A-Z][\w-]*(?: [A-Z][\w-]*)*',text)
        res=client.get('https://www.wikidata.org/w/api.php',params={
            'action':'wbsearchentities','language':'en','format':'json','limit':4,
            'search':topic[0] if topic and topic[0].lower() not in ('the','a','an') else query.split()[0]})
        args=[('Wikidata','https://www.wikidata.org/wiki/'+x['id'],x['label'],'',x.get('description'))
              for x in res.raise_for_status().json()['search'] if re.fullmatch(r'Q\d+',x['id'])]
    elif provider=='brave':
        res=client.get('https://api.search.brave.com/res/v1/web/search',params={'q':text,'count':8},
                       headers={'X-Subscription-Token':key(provider)})
        args=[('Brave Search',x['url'],x['title'],x.get('age'),x.get('description'))
              for x in res.raise_for_status().json().get('web',{}).get('results',[])]
    elif provider=='factcheck':
        res=client.get('https://factchecktools.googleapis.com/v1alpha1/claims:search',
                       params={'query':text,'pageSize':8},headers={'X-Goog-Api-Key':key(provider)})
        args=[(review.get('publisher',{}).get('name','Fact Check'),review['url'],
               review.get('title') or x.get('text'),review.get('reviewDate','')[:10],
               review.get('textualRating')) for x in res.raise_for_status().json().get('claims',[])
              for review in x.get('claimReview',[]) if review.get('url')]
    else:
        raise ValueError('Unknown provider.')
    rows=[]
    for values in args:
        try:
            rows.append(lead(*values))
        except ValueError:
            continue
    return rows[:8]


def investigate(text,providers):
    results=[]
    state={}
    with httpx.Client(headers={'User-Agent':AGENT},timeout=9,follow_redirects=False) as client, ThreadPoolExecutor(4) as pool:
        futures={}
        for name in dict.fromkeys(providers):
            if name in KEYS and not key(name):
                state[name]='key missing'
            else:
                futures[name]=pool.submit(lookup,client,name,text)
        for name,job in futures.items():
            try:
                items=job.result()
                state[name]='ok' if items else 'no results'
                for item in items:
                    results.append(dict(item,provider=name))
            except (ValueError,TypeError,KeyError,IndexError,AttributeError,httpx.HTTPError):
                state[name]='unavailable'
    return dict(status=state,results=results,notice='Open each page and inspect the original reporting before using an excerpt.')


def reverse(photo):
    token=key('vision')
    if not token:
        raise ValueError('Set GOOGLE_VISION_API_KEY in your local .env file.')
    photo=photo.copy()
    photo.thumbnail((1280,1280))
    buf=io.BytesIO()
    photo.save(buf,'JPEG',quality=88)
    payload={'requests':[{'image':{'content':base64.b64encode(buf.getvalue()).decode()},
                          'features':[{'type':'WEB_DETECTION','maxResults':10}]}]}
    try:
        res=httpx.post('https://vision.googleapis.com/v1/images:annotate',
                       headers={'X-Goog-Api-Key':token},json=payload,timeout=15)
        data=res.raise_for_status().json()['responses'][0]
        if 'error' in data:
            raise ValueError()
        rows=[]
        for item in data.get('webDetection',{}).get('pagesWithMatchingImages',[])[:10]:
            if item.get('url','').startswith('https://'):
                rows.append(lead('Google Vision',item['url'],item.get('pageTitle') or 'Matching page'))
        return rows
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,httpx.HTTPError):
        raise ValueError('Google Vision did not return a usable result. Check key, quota and connectivity.') from None
