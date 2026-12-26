"""An optional second local NLI model and conservative evidence aggregation."""
from functools import lru_cache
from difflib import SequenceMatcher
from ipaddress import ip_address
from publicsuffixlist import PublicSuffixList
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from model_setup import FEVER, checksum
from .stance import ROOT
from .guard import canonical, decide_pair

PSL = PublicSuffixList()
LABELS = ('supports', 'neutral', 'refutes')


def installed():
    return all((ROOT/'models'/name).is_file() for name, *_ in FEVER)


@lru_cache(maxsize=1)
def load():
    for name, _, _, digest in FEVER:
        path = ROOT/'models'/name
        if not path.is_file() or checksum(path) != digest:
            raise ValueError("Install the verified extended models with python model_setup.py --extended.")
    tok = Tokenizer.from_file(str(ROOT/'models/fever-tokenizer.json'))
    tok.enable_truncation(max_length=384)
    tok.enable_padding(pad_id=0, pad_token='[PAD]')
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.add_session_config_entry('session.intra_op.allow_spinning','0')
    model = ort.InferenceSession(str(ROOT/'models/fever.onnx'),options,
                                 providers=['CPUExecutionProvider'])
    return tok, model


def predict(pairs):
    if not pairs:
        return []
    tok, model = load()
    enc = tok.encode_batch(pairs)
    tensors = {k:np.array([getattr(e,attr) for e in enc],dtype=np.int64)
               for k,attr in [('input_ids','ids'),('attention_mask','attention_mask'),
                              ('token_type_ids','type_ids')]}
    logits = model.run(None, {i.name:tensors[i.name] for i in model.get_inputs()})[0]
    exp = np.exp(logits-logits.max(axis=1,keepdims=True))
    return [dict(zip(LABELS,[round(float(v),6) for v in row])) for row in exp/exp.sum(axis=1,keepdims=True)]


def classify(claim, evidence, probs, engine):
    """Keep the same context checks across all three local policies."""
    base = evidence['stance']
    label, note = decide_pair(claim, evidence, probs, .80)
    if canonical(claim)==canonical(evidence['text']) and evidence['origin'] in ('passage','bundle'):
        label, note = 'neutral', 'Repeating the claim does not independently establish it.'
    evidence.update(minilm_stance=base, deberta_scores=probs, deberta_stance=label)
    if engine == 'deberta':
        evidence.update(stance=label, explanation=note)
    elif engine == 'consensus':
        # A deterministic count rule alone does not constitute two model votes.
        agrees = (base == label != 'neutral' and evidence['raw_stance'] == base and
                  evidence['scores'][base] >= evidence['threshold'] and
                  max(probs,key=probs.get)==base and probs[base]>=.80)
        if not agrees:
            evidence.update(stance='neutral',explanation='Both inference models must independently clear their thresholds.')
        else:
            evidence.update(explanation='MiniLM and DeBERTa agree on this passage.')


def conflicting(items):
    return {e[key] for e in items for key in ('minilm_stance','deberta_stance')} >= {'supports','refutes'}


def domain(host):
    host = host.rstrip('.').lower().encode('idna').decode('ascii')
    try:
        ip_address(host)
        return None
    except ValueError:
        return PSL.privatesuffix(host)


def distinct_sources(items, identity):
    """Group similar directional passages before counting corroborating domains."""
    texts, domains = [], set()
    for item in items:
        if item['stance']=='neutral' or not item['url']:
            continue
        host = domain(identity(item['url'])[0])
        tokens = canonical(item['text']).split()
        if not host or host in domains:
            continue
        if any(SequenceMatcher(None, tokens, prev, autojunk=False).ratio() >= .90 for prev in texts):
            item['duplicate_source'] = True
            continue
        domains.add(host)
        texts.append(tokens)
    return sorted(domains)
