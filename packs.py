"""Download optional models once, with fixed revisions and local hash checks."""
import json
import os
import tempfile
from pathlib import Path
from model_setup import checksum, download

ROOT = Path(__file__).resolve().parent
PACKS = ROOT/'models/packs'
FILES = json.loads((ROOT/'data/packs.json').read_text(encoding='utf8'))
LANGUAGES = json.loads((ROOT/'data/languages.json').read_text(encoding='utf8'))


def ready(group):
    paths = [PACKS/k for k in FILES if k.startswith(group+'/')]
    return bool(paths) and all(p.is_file() for p in paths)


def verify_pack(group):
    if not ready(group):
        raise ValueError(f"Missing {group} pack. Run python model_setup.py --multimodal.")
    for k, (_, digest) in FILES.items():
        if k.startswith(group+'/') and checksum(PACKS/k) != digest:
            raise ValueError(f"Invalid model file {k}. Move it aside and run setup again.")


def install(groups):
    for key, (url, digest) in FILES.items():
        if key.split('/')[0] not in groups:
            continue
        target = PACKS/key
        if target.exists():
            if checksum(target) != digest:
                raise SystemExit(f"Move the unexpected file {key} aside and retry.")
            continue
        target.parent.mkdir(parents=True,exist_ok=True)
        print("Downloading", key, flush=True)
        try:
            with tempfile.TemporaryDirectory(dir=target.parent) as folder:
                tmp = Path(folder)/target.name
                with urlopen(url, timeout=120) as response, tmp.open('wb') as dst:
                    shutil.copyfileobj(response, dst, 1024*1024)
                if checksum(tmp) != digest:
                    raise SystemExit(f"Checksum mismatch on {key}. Download discarded.")
                os.replace(tmp,target)
        except OSError as exc:
            raise SystemExit(f"Cannot download {key}. Check connectivity and retry setup.") from exc
    print("Ready:", ", ".join(groups))
