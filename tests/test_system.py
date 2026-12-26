import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import api, tesseract
from app.pipeline import verify,decide,claims
from app.collectors.sources import collect,STORE
from app.verification.stance import predict,ROOT
from app.screening import screen

client=TestClient(api)


class Verification(unittest.TestCase):
    def test_three_decisions(self):
        result=verify((ROOT/'samples/claims.txt').read_text())
        self.assertEqual([r['verdict'] for r in result['claims']],['Supported','Refuted','Uncertain'])
        self.assertEqual([r['directional_count'] for r in result['claims']],[1,1,0])

    def test_model_order(self):
        a,b=predict([('Mars has two moons.','Mars has two moons.'),
                     ('Mars has no moons.','Mars has two moons.')])
        self.assertGreater(a['supports'],.8)
        self.assertGreater(b['refutes'],.8)

    def test_text_score_separate(self):
        with patch('app.pipeline.screen',return_value={'lower_score':1.0}):
            self.assertEqual(verify('City leaders approved a road.')['claims'][0]['verdict'],'Uncertain')

    def test_no_vocabulary(self):
        self.assertIsNone(screen('!')['lower_score'])

    def test_split(self):
        self.assertEqual(claims('U.S. voters voted.\nMars has rings.'),['U.S. voters voted.','Mars has rings.'])

    def test_empty(self):
        self.assertEqual(client.post('/api/verify',json={'text':'  '}).status_code,422)

    def test_limit(self):
        with self.assertRaises(ValueError):
            claims('Example. '*9)

    def test_question(self):
        self.assertEqual(verify('Mars has rings?')['claims'][0]['verdict'],'Uncertain')

    def test_conflict(self):
        self.assertEqual(decide([dict(stance='supports'),dict(stance='refutes')])[0],'Uncertain')

    def test_neutral(self):
        self.assertEqual(decide([dict(stance='neutral')])[0],'Uncertain')

    def test_low_confidence(self):
        with patch('app.pipeline.predict',return_value=[dict(supports=.7,neutral=.2,refutes=.1)]):
            row=verify('Mars has rings.')['claims'][0]
            self.assertEqual(row['directional_count'],0)
            self.assertEqual(row['verdict'],'Uncertain')

    def test_duplicate(self):
        row=verify('Mars has rings.',mode='passage',passage='Mars has no rings.\nMars has no rings.')['claims'][0]
        self.assertEqual(len(row['evidence']),1)

    def test_unrelated(self):
        self.assertFalse(verify('Mars has rings.',mode='passage',passage='The election is over.')['claims'][0]['evidence'])

    def test_offline(self):
        with patch('httpx.get',side_effect=AssertionError):
            r=verify('Mars has rings.',mode='snapshot',url=STORE[0]['url'])
            self.assertEqual(r['external_requests'],0)
            self.assertEqual(r['claims'][0]['verdict'],'Refuted')

    def test_miss(self):
        with patch('httpx.get',side_effect=AssertionError),self.assertRaises(ValueError):
            collect('snapshot','https://example.org/')

    def test_wiki(self):
        with patch('httpx.get') as get:
            get.return_value.json.return_value={'extract':'Mars has no rings.'}
            r=verify('Mars has rings.',mode='wikipedia',url='https://en.wikipedia.org/wiki/Mars')
            self.assertEqual(r['external_requests'],1)
            get.assert_called_once()
            self.assertEqual(r['claims'][0]['verdict'],'Refuted')

    def test_wrong_site(self):
        with self.assertRaises(ValueError):
            collect('wikipedia','https://example.org/wiki/Mars')

    def test_provenance(self):
        graph=verify('Mars has rings. Mars has no rings.')['graph']
        ids={node['id'] for node in graph['nodes']}
        self.assertEqual(len(ids),len(graph['nodes']))
        for edge in graph['edges']:
            self.assertIn(edge['source'],ids)
            self.assertIn(edge['target'],ids)
        self.assertTrue(any(e['relation']=='provides' for e in graph['edges']))

    def test_http(self):
        self.assertEqual(client.get('/').status_code,200)
        self.assertTrue(client.get('/api/health').json()['weights'])
        self.assertEqual(client.get('/api/sources').json(),STORE)
        self.assertEqual(client.post('/api/verify',json={'text':'Mars has two moons.'}).json()['claims'][0]['verdict'],'Supported')

    @unittest.skipUnless(tesseract(),'Tesseract optional')
    def test_image(self):
        r=client.post('/api/ocr',files={'file':('mars.png',(ROOT/'samples/mars.png').read_bytes())})
        self.assertIn('Mars has two moons',r.json()['text'])

    @unittest.skipUnless(tesseract(),'Tesseract optional')
    def test_bad_image(self):
        self.assertEqual(client.post('/api/ocr',files={'file':('x.png',b'not image')}).status_code,422)

    def test_ocr_unavailable(self):
        with patch('app.main.tesseract',return_value=None):
            self.assertEqual(client.post('/api/ocr',files={'file':('x.png',b'')}).status_code,503)

    def test_url_input_saved(self):
        with patch('httpx.stream',side_effect=AssertionError):
            resp=client.post('/api/import',json={'url':STORE[0]['url']})
            self.assertEqual(resp.json()['text'],STORE[0]['text'])
            self.assertEqual(resp.json()['external_requests'],0)

    def test_exclude_input(self):
        with self.assertRaises(ValueError):
            verify('Mars has rings.',mode='snapshot',url=STORE[0]['url'],input_url=STORE[0]['url']+'?ref=nav')

    def test_headline(self):
        with patch('httpx.stream') as stream:
            response=stream.return_value.__enter__.return_value
            response.headers={'content-type':'text/html'}
            response.iter_text.return_value=['<head><meta property="og:title" content="A new station opens"></head>']
            resp=client.post('/api/import',json={'url':'https://www.bbc.com/news/example'})
            self.assertEqual(resp.json()['text'],'A new station opens')
