"""Translation to English is a separate, inspectable step before inference."""
import re
import unicodedata
from functools import lru_cache
from threading import Lock
from importlib.util import find_spec

from packs import PACKS, LANGUAGES, ready, verify_pack

EN = 'eng_Latn'
LOCK = Lock()


def enabled():
    return ready('nllb') and all(find_spec(n) for n in ('ctranslate2','sentencepiece'))


def resolve(code,text):
    if code=='auto':
        from .studio import detect
        return detect(text)['language']
    return validate(code)


def validate(code):
    if code not in LANGUAGES:
        raise ValueError("Choose a language code from /api/languages.")
    return code


@lru_cache(maxsize=1)
def translator():
    if not enabled():
        raise ValueError("Install requirements-multilingual.txt and run python model_setup.py --languages.")
    import ctranslate2
    import sentencepiece
    verify_pack('nllb')
    path = PACKS/'nllb'
    sp = sentencepiece.SentencePieceProcessor(model_file=str(path/'sentencepiece.bpe.model'))
    model = ctranslate2.Translator(str(path),device='cpu',compute_type='int8',intra_threads=2)
    return sp,model


def digits(s):
    return sorted(re.findall(r'[0-9]+',''.join(str(unicodedata.decimal(c,c)) for c in s)))


def translate(lines,code):
    validate(code)
    if code==EN or not lines:
        return lines
    with LOCK:
        sp,model = translator()
        tokens=[[code]+sp.encode(x,out_type=str)+['</s>'] for x in lines]
        if any(len(x)>480 for x in tokens):
            raise ValueError("Shorten each translation segment to 480 tokens or fewer.")
        outputs=model.translate_batch(tokens, target_prefix=[[EN] for _ in tokens],
                                      beam_size=3,max_decoding_length=510,max_batch_size=4)
        translations=[]
        for src,result in zip(lines,outputs):
            seq=result.hypotheses[0]
            text=sp.decode(seq[1:]).strip()
            if not text or len(seq)>=509 or seq[0]!=EN:
                raise ValueError("Translation incomplete. Split long claims into shorter lines.")
            if digits(src) and digits(src)!=digits(text):
                raise ValueError("Digits changed in translation. Check numbers and supply a reviewed English version.")
            translations.append(text)
        return translations


def prepare(params):
    data=dict(params)
    lang=resolve(data.pop('language', EN),data['text'])
    source=data.pop('evidence_language',EN)
    if source!='auto':
        validate(source)
    elif data['mode']=='passage':
        source=resolve(source,data['passage'])
    trace={'language':lang,'evidence_language':source,'claims':[], 'passages':[]}
    if lang!=EN:
        lines=[x.strip() for x in data['text'].splitlines() if x.strip()]
        if not 1<=len(lines)<=8 or any(len(x)>500 for x in lines):
            raise ValueError('Use 1–8 short lines, one claim per line.')
        rendered=translate(lines,lang)
        from .pipeline import claims
        if any(len(claims(line)) != 1 for line in rendered):
            raise ValueError('The translation contains several statements. Use one claim per line.')
        trace['claims']=[dict(original=a,english=b) for a,b in zip(lines,rendered)]
        data['text']='\n'.join(rendered)
        if len(data['text'])>4000:
            raise ValueError('Shorten the translated claims.')
    if data['mode']=='passage' and source!=EN:
        lines=[x.strip() for x in data['passage'].splitlines() if x.strip()]
        if not 1<=len(lines)<=6 or any(len(x)>1000 for x in lines):
            raise ValueError("Use up to six short evidence passages.")
        rendered=translate(lines,source)
        trace['passages']=[dict(id=f'external-{i}',original=a,english=b) for i,(a,b) in enumerate(zip(lines,rendered))]
        data['passage']='\n'.join(rendered)
    elif data['mode']=='bundle':
        refs=[dict(r) for r in data['references']]
        for i,r in enumerate(refs,1):
            code=resolve(r.pop('language',None) or source,r['text'])
            if code==EN:
                continue
            original=r['text']
            r['text']=translate([original],code)[0]
            if len(r['text'])>1000:
                raise ValueError('Shorten the translated reference.')
            trace['passages'].append(dict(id=f'ref-{i}',language=code,original=original,english=r['text']))
        data['references']=refs
    return data,trace
