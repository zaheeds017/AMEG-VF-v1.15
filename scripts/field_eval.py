"""Offline AVeriTeC dev replay. Run with python -m scripts.field_eval dev.json."""
import argparse, csv, hashlib, json, statistics
from collections import Counter
from pathlib import Path
from app.pipeline import verify
from app.screening import screen

URL = 'https://raw.githubusercontent.com/MichSchli/AVeriTeC/main/data/dev.json'
SHA = '499793726b4a5406780928a3d9dedc48d6dd53de778f22437d129cacdb08e300'
BINARY = ('Supported', 'Refuted')


def passages(record):
    out = []
    for question in record['questions']:
        for a in question['answers']:
            if a['answer_type'] == 'Unanswerable':
                continue
            s = a.get('boolean_explanation') if a['answer_type'] == 'Boolean' else a['answer']
            s = ' '.join((s or '').split())[:990]
            if s and s not in out:
                out.append(s)
    return out[:6]


def evaluate(claim, mode, texts):
    if mode == 'passage' and not texts:
        return 'No evidence', 0, 0, '', 'No usable answer'
    try:
        result = verify(claim, mode=mode, passage='\n'.join(texts))
    except ValueError as exc:
        return 'Invalid', 0, 0, '', str(exc)
    parts = result['claims']
    labels = {p['verdict'] for p in parts}
    prediction = next(iter(labels)) if len(labels) == 1 else 'Uncertain'
    return (prediction, len(parts), sum(len(p['evidence']) for p in parts),
            result['elapsed_ms'], ' | '.join(p['reason'] for p in parts))


def metrics(rows, key):
    binary = [r for r in rows if r['reference'] in BINARY]
    other = [r for r in rows if r['reference'] not in BINARY]
    calls = [r for r in binary if r[key] in BINARY]
    correct = sum(r[key] == r['reference'] for r in calls)
    timings = sorted(r[key+'_ms'] for r in rows if r.get(key+'_ms') not in (None,''))
    timings = [v for v in timings if v is not None]
    return dict(total=len(rows), counts=dict(Counter(r[key] for r in rows)),
                by_label={label:dict(Counter(r[key] for r in rows if r['reference']==label))
                          for label in sorted({r['reference'] for r in rows})},
                binary=len(binary), decisions=len(calls), correct=correct, wrong=len(calls)-correct,
                coverage=len(calls)/len(binary) if binary else None,
                selective_accuracy=correct/len(calls) if calls else None,
                ambiguous=len(other), ambiguous_calls=sum(r[key] in BINARY for r in other),
                median_ms=statistics.median(timings) if timings else None,
                p95_ms=timings[int(.95*len(timings))] if timings else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data',type=Path,help=URL)
    parser.add_argument('--out',type=Path,default=Path('evaluation/field'))
    args = parser.parse_args()
    raw = args.data.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('Check dataset edition. Expected SHA-256 '+SHA)
    args.out.mkdir(parents=True,exist_ok=True)
    rows = []
    for i, record in enumerate(json.loads(raw)):
        claim = record['claim']
        texts = passages(record)
        row = dict(dev_id=i, country=record.get('location_ISO_code'), channel=record.get('reporting_source'),
                   claim_date=record.get('claim_date'), answer_count=len(texts))
        for mode in ('library', 'passage'):
            (row[mode],row[mode+'_parts'],row[mode+'_pairs'],row[mode+'_ms'],row[mode+'_reason']) = evaluate(
                    claim, mode, texts if mode=='passage' else [])
        row['screen'] = {'lower':'Refuted','upper':'Supported','unscored':'Unscored'}[screen(claim)['label']]
        row['reference'] = record['label']
        row['review_url'] = record['fact_checking_article']
        rows.append(row)
        if (i+1)%50==0:
            print(i+1,flush=True)
    with (args.out/'claims.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    groups={'all':rows}
    for col,values in (('country',('IN','US','NG','GB')),('channel',('Facebook','Twitter','Instagram'))):
        groups.update({v:[r for r in rows if r[col]==v] for v in values})
    results = {k:{mode:metrics(group,mode) for mode in ('library','passage','screen')} for k,group in groups.items()}
    (args.out/'metrics.json').write_text(json.dumps(dict(dataset=URL,sha256=SHA,groups=results),indent=2)+'\n')
    print(results['all'])


if __name__=='__main__':
    main()
