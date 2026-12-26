"""Install and verify the standard or extended offline model set."""
from pathlib import Path
import hashlib, os, shutil, tempfile
from urllib.request import urlopen, Request
MODELS = (
    ('semantic-model_quint8_avx2.onnx','sentence-transformers/all-MiniLM-L6-v2','1110a243fdf4706b3f48f1d95db1a4f5529b4d41','b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21'),
    ('model_quint8_avx2.onnx','cross-encoder/nli-MiniLM2-L6-H768','b95119ce93d3e065de6214e38cd4a97b0f2f2c6d','44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7'),
)

def checksum(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

FEVER_REPO = "Xenova/DeBERTa-v3-base-mnli-fever-anli"
FEVER_REV = "72a1ce83a0144efaf828b3c3844320a61197a53d"
FEVER = (
    ("fever.onnx", FEVER_REPO, FEVER_REV, "ab9da76bb06054ea6b921560c1ecf5683a9e4d96f0ea73d78d3b4a8990aea882"),
    ("fever-tokenizer.json", FEVER_REPO, FEVER_REV, "a86f883318afa11c8c10466f1bf4efaeb6ded28a52cbe57217a8fa0d0a2a87df"),
)


def ensure_models(extended=False):
    folder=Path(__file__).resolve().parent/'models'
    folder.mkdir(exist_ok=True)
    for name,repo,revision,digest in (MODELS + FEVER if extended else MODELS):
        dest=folder/name
        if dest.is_file():
            if checksum(dest)==digest:
                continue
            raise SystemExit(f'Unexpected file at {dest}. Move it aside before retrying.')
        print('Downloading',name,'from Hugging Face. Please wait.',flush=True)
        for ref in (revision,'main'):
            path={"fever.onnx":"onnx/model_quantized.onnx",
                  "fever-tokenizer.json":"tokenizer.json"}.get(name,"onnx/model_quint8_avx2.onnx")
            url=f'https://huggingface.co/{repo}/resolve/{ref}/{path}'
            try:
                with tempfile.TemporaryDirectory(dir=folder) as d:
                    temp=Path(d)/name
                    with urlopen(Request(url,headers={'User-Agent':'ClaimTrace-model-setup/3.0'}),timeout=90) as src, temp.open('wb') as dst:
                        shutil.copyfileobj(src,dst)
                    if checksum(temp)!=digest:
                        raise OSError('Model checksum did not match the tested release.')
                    os.replace(temp,dest)
                print('Verified',name,flush=True)
                break
            except OSError as exc:
                print(str(exc),flush=True)
        else:
            raise SystemExit(f'Unable to install {name}. Check network access and restart, or copy the verified file from the complete project into {folder}.')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--extended",action="store_true",help="Also install DeBERTa for offline evidence review")
    ensure_models(parser.parse_args().extended)
