"""Local CLIP similarity. Image scores cannot serve as factual evidence."""
from functools import lru_cache
from threading import Lock
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps
from tokenizers import Tokenizer
from packs import PACKS,verify_pack

LOCK = Lock()


@lru_cache(maxsize=1)
def load():
    verify_pack('clip')
    tok=Tokenizer.from_file(str(PACKS/'clip/tokenizer.json'))
    tok.no_truncation()
    tok.enable_padding(pad_id=49407,pad_token='<|endoftext|>')
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    opts.inter_op_num_threads=1
    opts.add_session_config_entry('session.intra_op.allow_spinning','0')
    model=ort.InferenceSession(str(PACKS/'clip/model_quantized.onnx'),opts,
                               providers=['CPUExecutionProvider'])
    return tok,model


def compare_captions(pic, captions):
    with LOCK:
        tok,model=load()
        enc=tok.encode_batch(captions)
        if any(len(t.ids)>77 for t in enc):
            raise ValueError("Use shorter image captions. CLIP accepts up to 77 tokens each.")
        crop=ImageOps.fit(pic.convert('RGB'),(224,224),method=Image.Resampling.BICUBIC)
        pixels=np.asarray(crop,dtype=np.float32)/255.
        pixels=(pixels-[.48145466,.4578275,.40821073])/[.26862954,.26130258,.27577711]
        tensors={'input_ids':np.array([e.ids for e in enc],dtype=np.int64),
                 'attention_mask':np.array([e.attention_mask for e in enc],dtype=np.int64),
                 'pixel_values':pixels.transpose(2,0,1)[None].astype(np.float32)}
        text,image=model.run(['text_embeds','image_embeds'],tensors)
        scores=(text@image[0])/np.maximum(np.linalg.norm(text,axis=1)*np.linalg.norm(image[0]),1e-9)
        if not np.all(np.isfinite(scores)):
            raise ValueError("The visual model could not compare this image.")
        return dict(model='CLIP ViT-B/32',captions=[dict(english=c,cosine=round(float(v),5))
                    for c,v in zip(captions,scores)],notice='Higher cosine means closer visual similarity. Neither the event, date, location nor authenticity is verified by this score.')
