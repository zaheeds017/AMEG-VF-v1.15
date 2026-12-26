"""Fetch the exact research splits. Keep these out of redistributed projects."""
import hashlib
from pathlib import Path
import httpx

SOURCES={
 'climate.parquet':('https://huggingface.co/datasets/tdiggelm/climate_fever/resolve/main/data/test-00000-of-00001.parquet','35a53b07a01714a097ee65acfd19b51cf0d5d03554add81970fa8116554951b0'),
 'liar.zip':('https://www.cs.ucsb.edu/~william/data/liar_dataset.zip',
             '611c1addad919743dde15822b87a60bfb760d8f85597f25289e34621800654c7'),
 'test.parquet':('https://huggingface.co/datasets/stanfordnlp/snli/resolve/main/plain_text/test-00000-of-00001.parquet',
                 '4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c')
}
if __name__=='__main__':
    folder=Path(__file__).resolve().parents[1]/'datasets'
    folder.mkdir(exist_ok=True)
    for name,(url,expected) in SOURCES.items():
        dest=folder/name
        if dest.is_file():
            raw=dest.read_bytes()
        else:
            r=httpx.get(url,follow_redirects=True,timeout=120)
            r.raise_for_status()
            raw=r.content
        if hashlib.sha256(raw).hexdigest()!=expected:
            raise ValueError(f'{name} differs from the recorded split. Do not mix results.')
        if not dest.is_file():
            dest.write_bytes(raw)
        print(name,'verified')
