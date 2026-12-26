"""Local reference store and optional public English Wikipedia introductions."""
import json
import re
from urllib.parse import quote,unquote,urlsplit
import httpx
from app.verification.stance import ROOT

STORE = json.loads((ROOT / 'data/evidence.json').read_text(encoding='utf8'))
STORE += json.loads((ROOT / 'data/capitals.json').read_text(encoding='utf8'))


def check_url(url):
    parsed = urlsplit(url)
    if any(ch.isspace() for ch in url) or '\\' in url:
        raise ValueError('Use a clean HTTPS link without spaces.')
    if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Use a valid HTTPS link without credentials.")
    return parsed


def collect(mode,url='',passage=''):
    if mode=='library':
        return STORE
    if mode=='snapshot':
        hits=[r for r in STORE if r['url'].rstrip('/')==url.rstrip('/')]
        if not hits:
            raise ValueError("No matching snapshot. Choose a saved page or paste a source excerpt.")
        return hits
    if mode=='passage':
        if url:
            check_url(url)
        if not passage.strip():
            raise ValueError('Paste an independent evidence passage.')
        chunks=[s.strip() for s in passage.splitlines() if s.strip()]
        source='User supplied'
    elif mode=='wikipedia':
        u=check_url(url)
        if u.netloc!='en.wikipedia.org' or not u.path.startswith('/wiki/') or len(u.path)<=6:
            raise ValueError('Enter an English Wikipedia article URL beginning https://en.wikipedia.org/wiki/')
        title=quote(unquote(u.path[6:]), safe='')
        endpoint='https://en.wikipedia.org/api/rest_v1/page/summary/'+title
        try:
            r=httpx.get(endpoint,timeout=8,headers={'User-Agent':'ClaimTrace/3.0 (educational evidence comparison; local client)'})
            r.raise_for_status()
            article=r.json()
            if article.get('type')=='disambiguation':
                raise ValueError('Please pick a specific article.')
            chunks=re.split(r'(?<=[.!?])\s+(?=[A-Z])',article.get('extract',''))[:6]
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            raise ValueError('Wikipedia is unavailable. Choose a saved page or paste an excerpt.') from exc
        source='Wikipedia'
    else:
        raise ValueError('Unknown retrieval mode.')
    if len(chunks)>6 or any(len(x)>1000 for x in chunks) or not any(chunks):
        raise ValueError('Use one to six nonempty passages, each up to 1,000 characters.')
    return [dict(id=f'external-{i}',subject='',source=source,origin=mode,url=url,text=s)
            for i,s in enumerate(chunks) if s.strip()]


def identity(url):
    """Compare page identities without tracking parameters or fragments."""
    p=check_url(url)
    return (p.hostname.lower().removeprefix('www.'),unquote(p.path).rstrip('/').casefold())


def import_url(url):
    """Return editable headline or summary text. Fetch only named public HTTPS sites."""
    from html.parser import HTMLParser

    class Metadata(HTMLParser):
        def __init__(self):
            super().__init__()
            self.fields={}
            self.title=False

        def handle_starttag(self,tag,attrs):
            d=dict(attrs)
            if tag=='title':
                self.title=True
            if tag=='meta' and d.get('content'):
                self.fields[d.get('property') or d.get('name')]=d['content']

        def handle_endtag(self,tag):
            if tag=='title':
                self.title=False

        def handle_data(self,value):
            if self.title:
                self.fields['title']=self.fields.get('title','')+value

    parsed=check_url(url)
    saved=[r for r in STORE if identity(r['url'])==identity(url)]
    if len(saved)>10:
        raise ValueError('This is a directory of reference facts. Type a claim and choose the library.')
    if saved:
        return dict(text=saved[0]['text'],origin='Saved excerpt',external_requests=0)
    if parsed.netloc=='en.wikipedia.org':
        return dict(text=collect('wikipedia',url)[0]['text'][:500],origin='Wikipedia introduction',external_requests=1)
    allowed={'www.bbc.com','www.bbc.co.uk','apnews.com','www.reuters.com','www.nasa.gov',
             'science.nasa.gov','www.isro.gov.in','www.thehindu.com','indianexpress.com',
             'www.factcheck.org','fullfact.org','www.altnews.in','www.pib.gov.in','pib.gov.in',
             'www.ndtv.com','www.indiatoday.in','www.hindustantimes.com','www.theguardian.com'}
    if parsed.netloc not in allowed:
        raise ValueError('This site is outside the import list. Paste the headline in the claim box instead.')
    parser=Metadata()
    try:
        with httpx.stream('GET',url,timeout=8,follow_redirects=False,
                          headers={'User-Agent':'ClaimTrace/3.0 (academic headline reader)'}) as r:
            r.raise_for_status()
            if 'text/html' not in r.headers.get('content-type',''):
                raise ValueError('This link does not return HTML.')
            used=0
            for part in r.iter_text(chunk_size=8192):
                parser.feed(part)
                used+=len(part)
                if '</head>' in part.lower() or used>=256000:
                    break
    except httpx.HTTPError as exc:
        raise ValueError('Cannot load this article. Try its final public link or paste the headline.') from exc
    for key in ['og:title','twitter:title','title','description']:
        value=' '.join(parser.fields.get(key,'').split())
        if len(value.split())>=3:
            description=' '.join((parser.fields.get('og:description') or parser.fields.get('description') or '').split())
            return dict(text=value[:500],description=description[:500],origin='Web headline',external_requests=1)
    raise ValueError('No headline found. Please paste the claim manually.')
