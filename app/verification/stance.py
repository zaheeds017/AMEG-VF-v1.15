"""The source passage is always the premise. No executable pickle weights."""
from pathlib import Path
from functools import lru_cache
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[2]
LABELS = ("refutes", "supports", "neutral")


@lru_cache(maxsize=1)
def load():
    tok = Tokenizer.from_file(str(ROOT / "models/tokenizer.json"))
    tok.enable_truncation(max_length=384)
    tok.enable_padding(pad_id=1, pad_token="<pad>")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    model = ort.InferenceSession(str(ROOT / "models/model_quint8_avx2.onnx"),
                                 opts, providers=["CPUExecutionProvider"])
    return tok, model


def predict(pairs):
    if not pairs:
        return []
    tokenizer, model = load()
    enc = tokenizer.encode_batch(pairs)
    inputs = {"input_ids": np.array([x.ids for x in enc], dtype=np.int64),
              "attention_mask": np.array([x.attention_mask for x in enc], dtype=np.int64)}
    logits = model.run(None, inputs)[0]
    exp = np.exp(logits - logits.max(axis=1, keepdims=True))
    return [dict(zip(LABELS, [round(float(v), 6) for v in row]))
            for row in exp / exp.sum(axis=1, keepdims=True)]
