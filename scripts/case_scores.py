"""Export model scores for three paper cases without redistributing source text."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

CASES = (54, 141, 182)


def export(records, path):
    with path.open('w', encoding='utf8', newline='') as output:
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(['dev_id', 'label', 'statement', 'passage', 'raw_stance',
                         'winning_score', 'threshold', 'filtered_stance', 'minilm'])
        for index, label, claims in records:
            for claim in claims:
                for pair in claim['evidence']:
                    stance = pair['raw_stance']
                    writer.writerow([index, label, claim['id'], pair['id'], stance,
                                     pair['scores'][stance], pair['threshold'],
                                     pair['stance'], claim['verdict']])


def records(path):
    from app.pipeline import verify
    from scripts.field_eval import SHA, passages
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('AVeriTeC checksum mismatch')
    items = json.loads(data)
    for index in CASES:
        item = items[index]
        result = verify(item['claim'], mode='passage', passage='\n'.join(passages(item)))
        yield index, item['label'], result['claims']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dev', type=Path)
    parser.add_argument('--out', type=Path, default=Path('evaluation/case_scores.csv'))
    args = parser.parse_args()
    export(records(args.dev), args.out)
