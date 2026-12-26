"""Mean-pool normalized MiniLM embeddings. No persistent user text cache."""
from functools import lru_cache
import numpy as np
from tokenizers import Tokenizer
import onnxruntime as ort
from .stance import ROOT


@lru_cache(maxsize=1)
def encoder():
    tok=Tokenizer.from_file(str(ROOT/'models/semantic-tokenizer.json'))
    tok.enable_truncation(max_length=256)
    tok.enable_padding()
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    opts.inter_op_num_threads=1
    opts.add_session_config_entry('session.intra_op.allow_spinning','0')
    session=ort.InferenceSession(str(ROOT/'models/semantic-model_quint8_avx2.onnx'),opts,
                                 providers=['CPUExecutionProvider'])
    return tok,session


def embed(texts):
    tok,model=encoder()
    enc=tok.encode_batch(texts)
    mask=np.asarray([e.attention_mask for e in enc],dtype=np.int64)
    tensors={'input_ids':np.asarray([e.ids for e in enc],dtype=np.int64),
             'attention_mask':mask,'token_type_ids':np.zeros_like(mask)}
    hidden=model.run(None,{t.name:tensors[t.name] for t in model.get_inputs()})[0]
    pooled=(hidden * mask[:,:,None]).sum(axis=1)
    vectors=pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-9)
    return vectors


def similarities(claim,records):
    if not records:
        return []
    vectors=embed([claim]+[r['text'] for r in records])
    return [round(float(np.clip(v,-1,1)),4) for v in vectors[1:]@vectors[0]]
