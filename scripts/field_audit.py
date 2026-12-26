"""Verify the saved field-study counts independently, without ML packages or a network."""
from pathlib import Path
import csv
import json
from collections import Counter

base=Path(__file__).resolve().parents[1]/'evaluation'/'field'

def records(filename):
    with (base/filename).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def audit():
    claims=records('claims.csv')
    assert [int(r['dev_id']) for r in claims]==list(range(500))
    assert all(r['library']=='Uncertain' for r in claims)
    labels={'Supported','Refuted'}
    primary=[r for r in claims if r['reference'] in labels]
    assert len(primary)==427
    assert sum(r['screen']==r['reference'] for r in primary)==210
    assert sum(r['passage_pairs']=='0' for r in claims)==171
    results=json.loads((base/'metrics.json').read_text())['groups']
    for name,group in results.items():
        sample=[r for r in claims if name=='all' or name in (r['country'],r['channel'])]
        for mode,report in group.items():
            assert report['counts']==Counter(r[mode] for r in sample)
            assert report['total']==len(sample)
            decisions=[r for r in sample if r['reference'] in labels and r[mode] in labels]
            assert len(decisions)==report['decisions']
            assert report['correct']==sum(r[mode]==r['reference'] for r in decisions)
            assert report['ambiguous_calls']==sum(r[mode] in labels and r['reference'] not in labels for r in sample)
    assert sum(r['passage'] in labels for r in primary)==29
    assert sum(r['passage']==r['reference'] for r in primary)==24
    links=records('links.csv')
    assert len(links)==12 and all(r['status']=='200' and r['contains']=='True' for r in links)
    pages=records('web_ocr.csv')
    assert len(pages)==12 and sum(r['exact']=='True' for r in pages)==11
    assert sum(int(r['words']) for r in pages)==148 and sum(int(r['edits']) for r in pages)==2
    for r in pages:
        assert (base/'captures'/f"article-{int(r['id']):02}.png").is_file()
    renders=records('ocr.csv')
    assert len(renders)==36 and all(r['exact']=='True' for r in renders)
    live=records('discovery.csv')
    assert len(live)==6 and all(r['verdict']=='Uncertain' and r['urls'].split(' | ')[0]==links[int(r['id'])-1]['url'] for r in live)
    print('Verified 500 claims, 12 imports, 48 OCR measurements and 6 live searches.')

if __name__=='__main__':
    audit()
