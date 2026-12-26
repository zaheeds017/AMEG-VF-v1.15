"""Recheck public links and OCR. See evaluation/field/README.md for dependencies."""
import argparse, json, re, csv, io, shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app.main import api
from PIL import Image,ImageFilter
from html import escape
from app.verification.stance import ROOT

DATA = ROOT/'evaluation/field'


def tokens(text):
    return re.findall(r'[^\W_]+', text.casefold())


def distance(a,b):
    prev = list(range(len(b)+1))
    for i,x in enumerate(a,1):
        line = [i]
        for j,y in enumerate(b,1):
            line.append(min(line[-1]+1,prev[j]+1,prev[j-1]+int(x!=y)))
        prev = line
    return prev[-1]


def save(out,filename,rows):
    with (out/filename).open('w',encoding='utf8',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def article(case):
    with TestClient(api) as client:
        r = client.post('/api/import',json={'url':case['url']})
        text = r.json().get('text','')
        reference = tokens(case['headline'])
        return dict(id=case['id'],publisher=case['publisher'],url=case['url'],status=r.status_code,
                    exact=tokens(text)==reference,contains=' '+ ' '.join(reference)+' ' in ' '+' '.join(tokens(text))+' ',
                    imported=text,detail=r.json().get('detail',''))


def ocr(cases,out,images):
    from playwright.sync_api import sync_playwright
    rows = []
    if images:
        images.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as pw, TestClient(api) as client:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        p = browser.new_page(java_script_enabled=False)
        for case in cases:
            for profile,width,pt in [('desktop',1000,38),('mobile',390,24)]:
                p.set_viewport_size(dict(width=width,height=800))
                p.set_content(f'<style>body{{margin:0}}h1{{font:bold {pt}px/1.23 Georgia,serif;'
                              'padding:22px;margin:0;color:#172338;background:white}</style>'
                              f'<h1>{escape(case["headline"])}</h1>')
                data = p.locator('h1').screenshot()
                if profile=='mobile':
                    low = Image.open(io.BytesIO(data)).convert('RGB')
                    low = low.resize((260,round(low.height*260/390))).filter(ImageFilter.GaussianBlur(.45))
                    buf = io.BytesIO()
                    low.save(buf,format='JPEG',quality=38)
                tests = [(profile,data,'png')]
                if profile=='mobile':
                    tests.append(('compressed',buf.getvalue(),'jpeg'))
                for name,raw,ext in tests:
                    fname = f'{case["id"]:02d}-{name}.{ext}'
                    if images:
                        (images/fname).write_bytes(raw)
                    resp = client.post('/api/ocr',files={'file':(fname,raw,'image/'+ext)})
                    text = ' '.join(resp.json().get('text','').split())
                    a,b = tokens(case['headline']),tokens(text)
                    rows.append(dict(id=case['id'],publisher=case['publisher'],profile=name,status=resp.status_code,
                                     exact=a==b,words=len(a),edits=distance(a,b),transcript=text,
                                     error=resp.json().get('detail','')))
        browser.close()
    save(out,'ocr.csv',rows)


def live(out):
    rows = []
    with TestClient(api) as client:
        for case in json.loads((DATA/'discovery_cases.json').read_text(encoding='utf8')):
            response = client.post('/api/verify',json={'text':case['claim'],'mode':'discover'})
            response.raise_for_status()
            result = response.json()
            item, = result['claims']
            links = [r['url'] for r in item['related']]
            rows.append(dict(id=case['id'],reference=case['reference'],verdict=item['verdict'],
                             review_found=case['review'] in links,leads=len(links),pairs=len(item['evidence']),
                             urls=' | '.join(links),requests=json.dumps(result['telemetry']),ms=result['elapsed_ms']))
    save(out,'discovery.csv',rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('test',choices=['links','ocr','live'])
    ap.add_argument('--out',type=Path,default=Path('replay'))
    ap.add_argument('--images',type=Path)
    args = ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    cases = json.loads((DATA/'articles.json').read_text(encoding='utf8'))
    if args.test=='links':
        with ThreadPoolExecutor(3) as pool:
            save(args.out,'links.csv',list(pool.map(article,cases)))
    elif args.test=='live':
        live(args.out)
    else:
        ocr(cases,args.out,args.images)


if __name__=='__main__':
    main()
