"""Opt-in lookup. Use complete introductions as evidence and feed links as reading leads."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import quote
import xml.etree.ElementTree as ET
import re
import httpx
from .sources import check_url

FEEDS={'Alt News':'https://www.altnews.in/feed/', 'Full Fact':'https://fullfact.org/feed/',
       'FactCheck.org':'https://www.factcheck.org/feed/'}
AGENT='ClaimTrace/3.0 (university claim verification app; interactive user requests)'
WIKI='https://en.wikipedia.org/'
STOP=set('with into that this have from they had will for the and but are were has not only about which said was its one how when new'.split())


def keywords(s):
    return list(dict.fromkeys(t for t in re.findall(r'[A-Za-z0-9-]{3,}',s) if t.lower() not in STOP))[:10]


def feed(client,name):
    r=client.get(FEEDS[name])
    r.raise_for_status()
    if len(r.content)>2000000 or b'<!DOCTYPE' in r.content.upper():
        raise ValueError('Invalid feed format')
    rows=[]
    for node in ET.fromstring(r.content).findall('.//item')[:20]:
        title=node.findtext('title','').strip()
        link=node.findtext('link','').strip()
        if not title or not link.startswith('https://'):
            continue
        check_url(link)
        date=node.findtext('pubDate','')
        try:
            date=parsedate_to_datetime(date).date().isoformat()
        except (ValueError,TypeError,OverflowError):
            date=''
        rows.append(dict(source=name,url=link,title=unescape(title)[:300],date=date))
    return rows


def wiki_search(client,query):
    r=client.get(WIKI+'w/rest.php/v1/search/page',params={'q':query,'limit':3})
    r.raise_for_status()
    return [p['key'] for p in r.json()['pages'] if p.get('key') and not p['key'].startswith('List_of_')][:2]


def summary(client,title):
    encoded=quote(title,safe='')
    r=client.get(WIKI+'api/rest_v1/page/summary/'+encoded)
    r.raise_for_status()
    d=r.json()
    if d.get('type')=='disambiguation':
        return []
    text=d.get('extract','')
    chunks=re.split(r'(?<=[.!?])\s+(?=[A-Z])',text)
    return [dict(id='wp-'+title+'-'+str(i),source='Wikipedia',subject=d.get('title',title),
                 url=WIKI+'wiki/'+encoded,text=t,origin='discovery',
                 revision=d.get('timestamp','')[:10]) for i,t in enumerate(chunks[:5]) if 15<=len(t)<=950]


def discover(parts):
    if len(parts)>3:
        raise ValueError('Online discovery checks up to three statements per run.')
    refs=[]
    links=[]
    log=[]
    queries=list(dict.fromkeys(' '.join(keywords(s)) for s in parts if not s.endswith('?')))
    queries=[q for q in queries if q]
    with httpx.Client(headers={'User-Agent':AGENT},timeout=6,follow_redirects=False) as client, ThreadPoolExecutor(6) as pool:
        def resolve(tasks):
            result=[]
            for name,task in tasks:
                try:
                    rows=task.result()
                    log.append({'provider':name,'status':'ok','items':len(rows)})
                    result.extend(rows)
                except (httpx.HTTPError,ET.ParseError,ValueError,KeyError,TypeError,AttributeError):
                    log.append({'provider':name,'status':'unavailable','items':0})
            return result
        feeds=[(n,pool.submit(feed,client,n)) for n in FEEDS]
        titles=resolve([('Wikipedia search',pool.submit(wiki_search,client,q)) for q in queries])
        refs=resolve([('Wikipedia introduction',pool.submit(summary,client,t)) for t in dict.fromkeys(titles)])
        links=resolve(feeds)
    return refs,links,dict(requests=log,queries=queries,checked_at=datetime.now(timezone.utc).isoformat())


def related(claim,links):
    tokens={s.lower() for s in keywords(claim)}
    matches=[]
    for item in links:
        shared=tokens.intersection(re.findall('[a-z0-9-]+',item['title'].lower()))
        if len(shared)>=2:
            matches.append(dict(item,matched=sorted(shared)))
    return sorted(matches,key=lambda i:-len(i['matched']))[:4]
