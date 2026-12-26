"""ClaimTrace 4.0. Explicit import and review endpoints, independent of verdicts."""
from typing import Literal
from fastapi import APIRouter, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from . import languages, studio, ranking
from .collectors import research
from .media import decode
from packs import ready

router=APIRouter(prefix='/api')


@router.get('/capabilities')
def capabilities():
    return dict(providers=research.enabled(),speech=ready('asr'),face_screen=ready('synthetic'))


class ShortText(BaseModel):
    text:str=Field(min_length=1,max_length=4000)


@router.post('/detect')
def detect(request:ShortText):
    try:
        return studio.detect(request.text)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


def limited(file,mb):
    data=file.file.read(mb*1024*1024+1)
    if len(data)>mb*1024*1024:
        raise HTTPException(413,f'Limit the file to {mb} MiB.')
    return data


@router.post('/pdf')
def pdf(file:UploadFile):
    try:
        return studio.pdf_text(limited(file,8))
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@router.post('/clip')
def clip(file:UploadFile):
    data=limited(file,25)
    try:
        return studio.read_clip(data)
    except (ImportError,ModuleNotFoundError) as exc:
        raise HTTPException(503,'Install the studio dependencies and restart.') from exc
    except (RuntimeError,ValueError,OSError,EOFError) as exc:
        raise HTTPException(422,'Use a playable WAV, MP3, M4A, MP4 or WebM clip up to 60 seconds. Check that the studio models are installed.') from exc


@router.post('/inspect')
def inspect_photo(file:UploadFile,face:bool=Form(False),web:bool=Form(False),consent:bool=Form(False)):
    if web and not consent:
        raise HTTPException(422,'Web matching requires permission to send this photo.')
    pic,meta,raw=decode(file)
    result=dict(metadata=meta,credentials=studio.credentials(raw,meta['format']))
    if face:
        try:
            result['experimental_face_score']=studio.face_screen(pic)
        except ValueError as exc:
            raise HTTPException(422,'Run the 4.0 installer to enable experimental screening.') from exc
    if web:
        try:
            result['matches']=research.reverse(pic)
        except ValueError as exc:
            result['web_error']=str(exc)
    return result


class Search(BaseModel):
    text:str=Field(min_length=1,max_length=500)
    providers:list[Literal['brave','factcheck','wikidata','gdelt']]=Field(min_length=1,max_length=4)
    consent:bool=False


@router.post('/research')
def research_lookup(request:Search):
    if not request.consent:
        raise HTTPException(422,'Confirm sharing the search text with the selected providers.')
    return research.investigate(request.text,request.providers)


class Passage(BaseModel):
    text:str=Field(min_length=1,max_length=1000)
    language:str=languages.EN


class Ranking(BaseModel):
    text:str=Field(min_length=1,max_length=500)
    language:str=languages.EN
    passages:list[Passage]=Field(min_length=1,max_length=40)


@router.post('/rank')
def rank(request:Ranking):
    try:
        if not request.text.strip() or any(not x.text.strip() for x in request.passages):
            raise ValueError('Use nonempty claims and passages.')
        for p in request.passages:
            p.language=languages.resolve(p.language,p.text)
        if sum(p.language!=languages.EN for p in request.passages)>8:
            raise ValueError('Limit the selection to eight passages for translation.')
        claim=languages.translate([request.text],languages.resolve(request.language,request.text))[0]
        texts=[languages.translate([p.text],p.language)[0] for p in request.passages]
        hits=ranking.search(claim,texts)
        for hit in hits:
            hit['language']=request.passages[hit['index']].language
            hit['english']=texts[hit['index']]
            hit['original']=request.passages[hit['index']].text
        return dict(claim=claim,hits=hits)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
