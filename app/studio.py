"""Bounded local ingestion and optional image assessments. No text or media storage."""
import base64
from functools import lru_cache
import io
import re
from threading import Lock

import numpy as np
from PIL import Image
from packs import PACKS, LANGUAGES, ready, verify_pack

SPEECH_LOCK = Lock()
FACE_LOCK = Lock()
CODES = {
    'af': 'afr', 'ak': 'aka', 'am': 'amh', 'ar': 'arb', 'as': 'asm', 'ba': 'bak',
    'be': 'bel', 'bg': 'bul', 'bm': 'bam', 'bn': 'ben', 'bo': 'bod', 'bs': 'bos',
    'ca': 'cat', 'cs': 'ces', 'cy': 'cym', 'da': 'dan', 'de': 'deu', 'dz': 'dzo',
    'ee': 'ewe', 'el': 'ell', 'en': 'eng', 'eo': 'epo', 'es': 'spa', 'et': 'est',
    'eu': 'eus', 'fa': 'pes', 'fi': 'fin', 'fj': 'fij', 'fo': 'fao', 'fr': 'fra',
    'ga': 'gle', 'gd': 'gla', 'gl': 'glg', 'gn': 'grn', 'gu': 'guj', 'ha': 'hau',
    'he': 'heb', 'hi': 'hin', 'hr': 'hrv', 'ht': 'hat', 'hu': 'hun', 'hy': 'hye',
    'id': 'ind', 'ig': 'ibo', 'is': 'isl', 'it': 'ita', 'ja': 'jpn', 'jv': 'jav',
    'ka': 'kat', 'kg': 'kon', 'ki': 'kik', 'kk': 'kaz', 'km': 'khm', 'kn': 'kan',
    'ko': 'kor', 'ks': 'kas', 'ky': 'kir', 'lb': 'ltz', 'lg': 'lug', 'li': 'lim',
    'ln': 'lin', 'lo': 'lao', 'lt': 'lit', 'lv': 'lvs', 'mi': 'mri', 'mk': 'mkd',
    'ml': 'mal', 'mr': 'mar', 'mt': 'mlt', 'my': 'mya', 'nb': 'nob', 'ne': 'npi',
    'nl': 'nld', 'nn': 'nno', 'no': 'nob', 'ny': 'nya', 'oc': 'oci', 'or': 'ory',
    'pa': 'pan', 'pl': 'pol', 'pt': 'por', 'rn': 'run', 'ro': 'ron', 'ru': 'rus',
    'rw': 'kin', 'sa': 'san', 'sc': 'srd', 'sd': 'snd', 'sg': 'sag', 'si': 'sin',
    'sk': 'slk', 'sl': 'slv', 'sm': 'smo', 'sn': 'sna', 'so': 'som', 'sq': 'als',
    'sr': 'srp', 'ss': 'ssw', 'st': 'sot', 'su': 'sun', 'sv': 'swe', 'sw': 'swh',
    'ta': 'tam', 'te': 'tel', 'tg': 'tgk', 'th': 'tha', 'ti': 'tir', 'tk': 'tuk',
    'tl': 'tgl', 'tn': 'tsn', 'tr': 'tur', 'ts': 'tso', 'tt': 'tat', 'tw': 'twi',
    'ug': 'uig', 'uk': 'ukr', 'ur': 'urd', 'vi': 'vie', 'wo': 'wol', 'xh': 'xho',
    'yo': 'yor', 'zh': 'zho', 'zh-cn': 'zho', 'zh-tw': 'zho', 'zu': 'zul',
}


def language_code(iso):
    if iso in ('zh-cn','zh-tw','zh'):
        return 'zho_Hant' if iso=='zh-tw' else 'zho_Hans'
    return next((k for k in LANGUAGES if k.startswith(CODES.get(iso,'?')+'_')),None)


@lru_cache(maxsize=1)
def detector():
    from importlib.metadata import distribution
    import fasttext
    model=distribution('fast-langdetect').locate_file('fast_langdetect/resources/lid.176.ftz')
    return fasttext.load_model(str(model))


def detect(text):
    clean=' '.join(text.split())
    if sum(c.isalpha() for c in clean)<3:
        raise ValueError('Type a few more letters or choose a language.')
    labels,scores=detector().predict(clean)
    iso=labels[0].removeprefix('__label__')
    code=language_code(iso)
    uncertain=scores[0]<.60
    if uncertain or not code:
        from langdetect.lang_detect_exception import LangDetectException
        from langdetect import detect_langs,DetectorFactory
        DetectorFactory.seed=0
        try:
            guess=detect_langs(clean)[0]
            alt=language_code(guess.lang)
            if alt and (not code or (scores[0]<.4 and guess.prob>.93)):
                code=alt
        except (LangDetectException,IndexError):
            pass
    if not code:
        raise ValueError('Choose the language and script manually.')
    return dict(language=code,name=LANGUAGES[code]['name'],ambiguous=uncertain)


def pdf_text(data):
    from pypdf import PdfReader
    if not data.startswith(b'%PDF-'):
        raise ValueError('Choose a valid text PDF.')
    try:
        pdf=PdfReader(io.BytesIO(data))
        if pdf.is_encrypted or len(pdf.pages)>20:
            raise ValueError('Use an unencrypted PDF with up to 20 pages.')
        items=[]
        for page_no,page in enumerate(pdf.pages,1):
            text=' '.join((page.extract_text() or '').split())
            for line in re.split(r'(?<=[.!?।。])\s+',text):
                if line:
                    items.append(dict(page=page_no,text=line[:1000],truncated=len(line)>1000))
                if len(items)>=40:
                    return dict(items=items,limited=True)
    except Exception as exc:
        raise ValueError('Use a readable, unencrypted text PDF with up to 20 pages.') from exc
    if not items:
        raise ValueError('No selectable text. Use Read image on a screenshot of the page.')
    return dict(items=items,limited=False)


@lru_cache(maxsize=1)
def speech_model():
    verify_pack('asr')
    from faster_whisper import WhisperModel
    return WhisperModel(str(PACKS/'asr'),device='cpu',compute_type='int8',
                        cpu_threads=2,local_files_only=True)


def read_clip(data):
    try:
        import av
    except ImportError:
        raise ValueError('Run the 4.0 installer to enable audio and video.') from None
    # Restrict the container format before opening any file.
    fmt = ('wav' if data.startswith(b'RIFF') and data[8:12]==b'WAVE' else
           'mov' if data[4:8]==b'ftyp' else
           'mp3' if data.startswith(b'ID3') or (data[:1]==b'\xff' and data[1:2]>=b'\xe0') else
           'matroska' if data.startswith(b'\x1aE\xdf\xa3') else None)
    if not fmt:
        raise ValueError('Use WAV, MP3, M4A, MP4 or WebM.')
    frames=[]
    audio=[]
    with av.open(io.BytesIO(data),format=fmt,options={'protocol_whitelist':'pipe'}) as src:
        if src.duration and src.duration>61*av.time_base:
            raise ValueError('Trim the clip to 60 seconds or less.')
        streams=[s for s in src.streams if s.type in ('audio','video')]
        if not streams or len(streams)>2 or len(set(s.type for s in streams))!=len(streams):
            raise ValueError('Choose one audio track and at most one video track.')
        for s in streams:
            if s.type=='video' and s.codec_context.width*s.codec_context.height>4096*2160:
                raise ValueError('Use a video at or below 4K resolution.')
        resampler=av.AudioResampler(format='s16',layout='mono',rate=16000)
        interval=(src.duration or 15*av.time_base)/av.time_base/3
        samples=0
        count=0
        for frame in src.decode():
            if isinstance(frame,av.AudioFrame):
                for chunk in resampler.resample(frame):
                    samples+=chunk.samples
                    if samples>61*16000:
                        raise ValueError('Trim the recording to 60 seconds.')
                    audio.append(chunk.to_ndarray().reshape(-1))
            else:
                count+=1
                if count>3600 or frame.width*frame.height>4096*2160:
                    raise ValueError('Reduce video length or resolution.')
                t=frame.time or 0
                if len(frames)<3 and (not frames or t>=len(frames)*interval):
                    img=frame.to_image()
                    img.thumbnail((720,480))
                    buf=io.BytesIO()
                    img.save(buf,'JPEG',quality=88)
                    frames.append(dict(seconds=round(t,2),jpeg=base64.b64encode(buf.getvalue()).decode()))
    segments=[]
    code=None
    if audio:
        if not ready('asr'):
            raise ValueError('Run the 4.0 installer for local speech transcription.')
        with SPEECH_LOCK:
            parts,info=speech_model().transcribe(np.concatenate(audio).astype(np.float32)/32768,
                         beam_size=3,condition_on_previous_text=False,vad_filter=True)
            code=language_code(info.language)
            segments=[dict(start=round(p.start,2),end=round(p.end,2),text=p.text.strip()) for p in parts]
    if not segments and not frames:
        raise ValueError('No intelligible speech or video frames found.')
    return dict(segments=segments,frames=frames,language=code)


def credentials(data,format_name):
    try:
        import c2pa
    except (ImportError,OSError):
        return {'status':'C2PA reader unavailable'}
    try:
        settings=c2pa.Settings.from_dict({'verify':{'remote_manifest_fetch':False,'verify_trust':True}})
        with c2pa.Context(settings=settings) as ctx:
            with c2pa.Reader('image/'+format_name.lower(),io.BytesIO(data),context=ctx) as reader:
                manifest=reader.get_active_manifest() or {}
                return dict(status=str(reader.get_validation_state()),generator=str(manifest.get('claim_generator',''))[:150])
    except Exception as exc:
        if 'ManifestNotFound' in type(exc).__name__:
            return {'status':'No embedded credentials found'}
        return {'status':'Credentials could not be validated'}


@lru_cache(maxsize=1)
def synthetic_model():
    import onnxruntime as ort
    verify_pack('synthetic')
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    opts.add_session_config_entry('session.intra_op.allow_spinning','0')
    return ort.InferenceSession(str(PACKS/'synthetic/model_quantized.onnx'),opts,
                                providers=['CPUExecutionProvider'])


def face_screen(photo):
    with FACE_LOCK:
        model=synthetic_model()
        pixels=np.asarray(photo.convert('RGB').resize((224,224),Image.Resampling.BILINEAR),dtype=np.float32)
        x=(pixels/127.5-1).transpose(2,0,1)[None]
        logits=model.run(None,{model.get_inputs()[0].name:x})[0][0]
        prob=np.exp(logits-logits.max())
        return round(float(prob[1]/prob.sum()),4)
