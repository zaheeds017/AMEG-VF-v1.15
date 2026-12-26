import io
import os
import shutil
import subprocess
from pathlib import Path
from PIL import ImageOps
from .media import decode,compare
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from .pipeline import verify
from .verification.review import available
from .verification.offline import installed
from .collectors.sources import STORE, import_url
from .verification.stance import ROOT

api = FastAPI(title='ClaimTrace',version='3.1',description='Evidence-relative English claim verification for research.')
app = api


def tesseract():
    binary=shutil.which('tesseract')
    if not binary and os.name=='nt':
        path=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Tesseract-OCR/tesseract.exe'
        if path.exists():
            binary=str(path)
    return binary


class Reference(BaseModel):
    text: str=Field(min_length=1,max_length=1000)
    url: str=Field(default='',max_length=1000)
    date: str=Field(default='',max_length=10,pattern=r'^(?:[0-9]{4}-[0-9]{2}-[0-9]{2})?$')


class Input(BaseModel):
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


@api.get('/api/health')
def health():
    return dict(extended=installed(),reviewers=available(),version='3.1',passages=len(STORE),pages=len({e['url'] for e in STORE}),
                ocr=bool(tesseract()),weights=(ROOT/'models/model_quint8_avx2.onnx').is_file())


@api.get('/api/sources')
def sources():
    return STORE


@api.post('/api/verify')
def analyze(request:Input):
    try:
        return verify(**request.model_dump())
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@api.post('/api/ocr')
def read_image(file:UploadFile):
    if not tesseract():
        raise HTTPException(503,'Install Tesseract with English language data and restart, or type the text manually.')
    pic,details,_=decode(file)
    w,h=pic.size
    gray=ImageOps.autocontrast(pic.convert('L'))
    if max(gray.size)<1100:
        gray=gray.resize((gray.width*2,gray.height*2))
    buf=io.BytesIO()
    gray.save(buf,format='PNG')
    try:
        done=subprocess.run([tesseract(),'stdin','stdout','-l','eng','--psm','6'],
                            input=buf.getvalue(),capture_output=True,timeout=20,check=True)
    except (OSError,subprocess.SubprocessError) as exc:
        raise HTTPException(422,'OCR failed. Check Tesseract English data or try a clearer image.') from exc
    text=done.stdout.decode('utf8',errors='replace').strip()
    if not text:
        raise HTTPException(422,'No text detected. Try a clearer image or enter the text manually.')
    return dict(text=text,metadata=details,info=f'English OCR, {w} × {h} pixels')


@api.post('/api/compare')
def compare_images(first:UploadFile,second:UploadFile):
    return compare(first,second)


api.mount('/', StaticFiles(directory=ROOT/'web',html=True),name='site')
