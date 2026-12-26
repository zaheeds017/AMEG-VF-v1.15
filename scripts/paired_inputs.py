"""Paired cross-language and OCR audit on XNLI. Only numeric IDs and outputs are saved."""
import argparse
import csv
import hashlib
import io
import random
import unicodedata
from pathlib import Path

import duckdb
from fastapi import HTTPException, UploadFile
from PIL import Image, ImageDraw, ImageFont
from app.main import read_image
from packs import verify_pack
from app.languages import prepare
from app.pipeline import verify
from app.studio import detect
from scripts.compare_offline import replay, ENGINES

SHA='c5e6263b0872a3914c9bc165bfe3883e433aa2066c3fa3b9d142829a9b122518'
LABELS=['Supported','Uncertain','Refuted']
ROUTES=[('en_auto','en','eng_Latn'),('es_auto','es','spa_Latn'),
        ('hi_auto','hi','hin_Deva'),('hi_fixed','hi','hin_Deva'),('hi_ocr','hi','hin_Deva')]


def scan(text,font):
    lines=['']
    for token in text.split():
        line=(lines[-1]+' '+token).strip()
        if font.getlength(line)>1400:
            lines.append(token)
        else:
            lines[-1]=line
    card=Image.new('RGB',(1500,80+82*len(lines)),'white')
    draw=ImageDraw.Draw(card)
    for i,line in enumerate(lines):
        draw.text((50,32+i*82),line,font=font,fill='black')
    buf=io.BytesIO()
    card.save(buf,format='PNG')
    buf.seek(0)
    return ' '.join(read_image(UploadFile(file=buf,filename='fixture.png'),'hin_Deva')['text'].split())


def norm(s):
    return ' '.join(unicodedata.normalize('NFC',s).split())


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('parquet',type=Path)
    ap.add_argument('--font',default='/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf')
    ap.add_argument('--out',type=Path,default=Path('evaluation/paired_inputs.csv'))
    args=ap.parse_args()
    if hashlib.sha256(args.parquet.read_bytes()).hexdigest()!=SHA:
        raise ValueError('Check the XNLI validation revision')
    verify_pack("ocr")
    font=ImageFont.truetype(args.font,46)
    db=duckdb.connect(config={'threads':1})
    data=db.execute('select * from read_parquet(?)',[str(args.parquet)]).fetchall()
    rng=random.Random(401)
    chosen=sorted(i for label in range(3) for i in rng.sample([j for j,d in enumerate(data) if d[2]==label],30))
    assert [i for i in chosen if not any('\u0900' <= c <= '\u097f' for c in dict(zip(data[i][1]['language'],data[i][1]['translation']))['hi'])] == [223,288,2057]
    with args.out.open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['row','label','route','input_language','ocr_exact','status',*ENGINES])
        for n,i in enumerate(chosen,1):
            premise,hypothesis,gold=data[i]
            h=dict(zip(hypothesis['language'],hypothesis['translation']))
            cache={}
            for route,lang,expected in ROUTES:
                original=h[lang]
                code,exact,status='','','ok'
                results={k:'Uncertain' for k in ENGINES}
                try:
                    text=original
                    if route=='hi_ocr':
                        text=scan(original,font)
                        exact=int(norm(text)==norm(original))
                    code=detect(text)['language'] if route.endswith('_auto') else expected
                    key=(text,code)
                    if key not in cache:
                        params,_=prepare(dict(text=text,language=code,mode='passage',passage=premise['en']))
                        cache[key]=replay(verify(**params)['claims'])
                    results=cache[key]
                except HTTPException as exc:
                    if exc.status_code!=422 or 'install' in str(exc.detail).lower():
                        raise
                    status='ocr_error'
                except ValueError as exc:
                    if 'Install' in str(exc):
                        raise
                    status='input_rejected'
                writer.writerow([i,LABELS[gold],route,code,exact,status,*[results[k] for k in ENGINES]])
            f.flush()
            print(n,i,flush=True)


if __name__=='__main__':
    main()
