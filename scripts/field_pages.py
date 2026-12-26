"""Optional live publisher H1 capture with active content disabled. Run from the project root."""
import argparse, json, shutil, httpx
from urllib.parse import urlsplit
from pathlib import Path
from playwright.sync_api import sync_playwright
from scripts.field_inputs import api, TestClient, save, tokens, distance, DATA

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=Path('replay'))
    ap.add_argument('--images',type=Path)
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    if args.images:
        args.images.mkdir(exist_ok=True,parents=True)
    records=[]
    cache={}
    with sync_playwright() as pw, TestClient(api) as client, httpx.Client(timeout=7,headers={
            'User-Agent':'ClaimTrace/3.0 (academic headline reader)'}) as web:
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        for case in json.loads((DATA/'articles.json').read_text(encoding='utf8')):
            p=b.new_page(java_script_enabled=False,viewport={'width':1280,'height':900})
            p.set_default_timeout(12000)
            record=dict(id=case['id'],publisher=case['publisher'],status='failed',css=0,feed_match=False,
                        displayed='',transcript='',words=0,edits=0,exact=False,error='')
            def route(r):
                req=r.request
                if (req.resource_type not in ('document','stylesheet') or
                    urlsplit(req.url).netloc!=urlsplit(case['url']).netloc or
                    not req.url.startswith('https://')):
                    return r.abort()
                try:
                    if req.url not in cache:
                        resp=web.get(req.url)
                        resp.raise_for_status()
                        cache[req.url]=(resp.headers.get('content-type',''),resp.content)
                    mime,body=cache[req.url]
                    if req.resource_type=='stylesheet':
                        record['css']+=1
                    return r.fulfill(body=body,content_type=mime)
                except httpx.HTTPError:
                    return r.abort()
            p.route('**/*',route)
            try:
                p.goto(case['url'],wait_until='domcontentloaded',timeout=60000)
                locator=p.locator('h1:visible').first
                shown=' '.join(locator.inner_text().split())
                record.update(displayed=shown,feed_match=tokens(shown)==tokens(case['headline']))
                raw=locator.screenshot(timeout=20000)
                name=f"article-{case['id']:02}.png"
                if args.images:
                    (args.images/name).write_bytes(raw)
                resp=client.post('/api/ocr',files={'file':(name,raw,'image/png')})
                text=' '.join(resp.json().get('text','').split())
                a,c=tokens(shown),tokens(text)
                record.update(status=str(resp.status_code),transcript=text,words=len(a),edits=distance(a,c),
                              exact=a==c,error=resp.json().get('detail',''))
            except Exception as exc:
                record['error']=str(exc).splitlines()[0][:170]
            finally:
                p.close()
            records.append(record)
            print(case['id'],record['status'],record['feed_match'],record['exact'],record['error'],flush=True)
            save(args.out,'web_ocr.csv',records)
        b.close()
if __name__=='__main__':
    main()
