import io
import os
import shutil
import subprocess
from pathlib import Path
from PIL import ImageOps
from .media import decode,compare
from fastapi import FastAPI, HTTPException, UploadFile, Form
from pydantic import ValidationError
from . import languages, vision
from packs import PACKS, LANGUAGES, ready
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from .pipeline import verify, claims
from .verification.review import available
from .verification.offline import installed
from .collectors.sources import STORE, import_url
from .verification.stance import ROOT

api = FastAPI(title='ClaimTrace',version='4.0',description='Multilingual evidence and image-caption review for research.')
from .extensions import router
api.include_router(router)
app = api


def tesseract():
    binary=shutil.which('tesseract')
    if not binary and os.name=='nt':
        path=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Tesseract-OCR/tesseract.exe'
        if path.exists():
            binary=str(path)
    return binary


class Reference(BaseModel):
    language: str | None = None
    text: str=Field(min_length=1,max_length=1000)
    url: str=Field(default='',max_length=1000)
    date: str=Field(default='',max_length=10,pattern=r'^(?:[0-9]{4}-[0-9]{2}-[0-9]{2})?$')


class Input(BaseModel):
    language: str = languages.EN
    evidence_language: str = languages.EN
    engine: Literal['minilm','deberta','consensus']='minilm'
    reviewer: Literal['local','openai','gemini','anthropic']='local'
    cloud_consent: bool=False
    strict: bool=False
    references: list[Reference]=Field(default_factory=list,max_length=6)
    text: str = Field(min_length=1,max_length=4000)
    mode: Literal['library','snapshot','passage','wikipedia','bundle','discover']='library'
    url: str = Field(default='',max_length=1000)
    passage: str = Field(default='',max_length=6000)
    input_url: str = Field(default="",max_length=1000)
    image_info: str | None = Field(default=None,max_length=100)


class Link(BaseModel):
    url: str = Field(min_length=1,max_length=1000)


@api.post('/api/import')
def read_link(request:Link):
    try:
        return import_url(request.url.strip())
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@api.get('/api/languages')
def language_list():
    return dict(languages=LANGUAGES,translation=languages.enabled(),vision=ready('clip'),
                ocr_packs=ready('ocr'),ocr_binary=bool(tesseract()))


class Preview(BaseModel):
    text: str = Field(min_length=1,max_length=4000)
    language: str


@api.post('/api/translate')
def preview(request:Preview):
    try:
        _,trace=languages.prepare(dict(**request.model_dump(),mode='library'))
        if trace['language'] == languages.EN:
            trace['claims']=[dict(original=s,english=s) for s in claims(request.text)]
        return trace
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@api.get('/api/health')
def health():
    return dict(extended=installed(),reviewers=available(),version='4.0',passages=len(STORE),pages=len({e['url'] for e in STORE}),
                ocr=bool(tesseract()),weights=(ROOT/'models/model_quint8_avx2.onnx').is_file())


@api.get('/api/sources')
def sources():
    return STORE


@api.post('/api/verify')
def analyze(request:Input):
    try:
        params, trace=languages.prepare(request.model_dump())
        return finish(params,trace)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


def finish(params,trace):
    result=verify(**params)
    result['translation']=trace
    originals={r['id']:r['original'] for r in trace['passages']}
    for row in result['claims']:
        for e in row['evidence']:
            if e['id'] in originals:
                e['original_text']=originals[e['id']]
    return result


@api.post('/api/multimodal')
def multimodal(file:UploadFile,payload:str=Form(...,max_length=30000),
               alternative:str=Form('',max_length=500)):
    """Upload a photo with one claim, plus an optional alternative caption."""
    try:
        request=Input.model_validate_json(payload)
        pic,metadata,_=decode(file)
        params,trace=languages.prepare(request.model_dump())
        if len(claims(params['text']))!=1:
            raise ValueError("Check one short caption at a time with a photo.")
        captions=[params['text'].strip()]
        if alternative.strip():
            captions.extend(languages.translate([alternative.strip()],trace['language']))
        visual=vision.compare_captions(pic,captions)
        for row,original in zip(visual['captions'],[request.text,alternative]):
            row['original']=original
        result=finish(params,trace)
        result['visual']=dict(visual,metadata=metadata)
        result['graph']['nodes'].append(dict(id='photo',kind='image',label='Caption comparison'))
        result['graph']['edges'].append(dict(source='photo',target='c1',relation='compared visually'))
        return result
    except ValidationError as exc:
        raise HTTPException(422,'Use a valid verification request in the payload field.') from exc
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@api.post('/api/ocr')
def read_image(file:UploadFile,language:str=Form(languages.EN)):
    if not tesseract():
        raise HTTPException(503,'Install Tesseract with English language data and restart, or type the text manually.')
    entry=LANGUAGES.get(language)
    if not entry or not entry['ocr']:
        raise HTTPException(422,'No OCR pack for this language. Type or paste the text instead.')
    code=entry['ocr']
    args=[tesseract(),'stdin','stdout','-l',code,'--psm','6']
    if (PACKS/'ocr'/(code+'.traineddata')).is_file():
        args.extend(['--tessdata-dir',str(PACKS/'ocr')])
    pic,details,_=decode(file)
    w,h=pic.size
    gray=ImageOps.autocontrast(pic.convert('L'))
    if max(gray.size)<1100:
        gray=gray.resize((gray.width*2,gray.height*2))
    buf=io.BytesIO()
    gray.save(buf,format='PNG')
    try:
        done=subprocess.run(args,
                            input=buf.getvalue(),capture_output=True,timeout=20,check=True)
    except (OSError,subprocess.SubprocessError) as exc:
        raise HTTPException(422,'Check the selected language and install its OCR data with python model_setup.py --languages.') from exc
    text=done.stdout.decode('utf8',errors='replace').strip()
    if not text:
        raise HTTPException(422,'No text detected. Try a clearer image or enter the text manually.')
    return dict(text=text,metadata=details,language=language,info=f"{entry['name']} OCR, {w} × {h} pixels")


@api.post('/api/compare')
def compare_images(first:UploadFile,second:UploadFile):
    return compare(first,second)


api.mount('/', StaticFiles(directory=ROOT/'web',html=True),name='site')
