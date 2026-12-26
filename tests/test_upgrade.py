import unittest
from unittest.mock import patch
from io import BytesIO
from PIL import Image
from fastapi.testclient import TestClient
from app.main import api
from app.pipeline import verify
from app.collectors.discover import related
from app.verification.guard import exact_count,context,decide_pair
from app.verification.stance import ROOT

client=TestClient(api)
CLAIM='Mars has two moons.'
REFS=[dict(text='Mars has two moons called Phobos and Deimos.',url='https://a.example.org/mars'),
      dict(text='The planet Mars has two moons.',url='https://b.example.com/article')]


class Upgrade(unittest.TestCase):
    def test_count_discrepancy(self):
        c=verify('The solar system has nine planets.')['claims'][0]
        self.assertEqual(c['verdict'],'Refuted')
        self.assertIn('Count mismatch',c['evidence'][0]['explanation'])

    def test_no_numeric_overrides(self):
        for p in ['The town has at least ten schools.', 'The town has 2.5 schools.', 'Another town has 15 schools.',
                  'The town has 3 hospitals.', 'The town has two schools.', 'The town has 3 schools and 2 schools.']:
            self.assertIsNone(exact_count('The town has 2 schools.',p),p)

    def test_number_guard(self):
        result=decide_pair('The budget grew by 40 percent.',dict(text='The budget grew by 20 percent.',relevance=.9,similarity=.97),dict(supports=.99),.8)
        self.assertEqual(result[0],'neutral')

    def test_different_city(self):
        r=verify('Delhi opened 20 new schools.',mode='passage',passage='Mumbai opened 20 new schools.')
        self.assertEqual(r['claims'][0]['verdict'],'Uncertain')

    def test_different_year(self):
        self.assertTrue(context('The city opened 100 schools in 2020.','The city opened 100 schools in 2024.'))

    def test_uncited_copy(self):
        self.assertEqual(verify(CLAIM,'passage',passage=CLAIM)['claims'][0]['verdict'],'Uncertain')

    def test_strict_source(self):
        r=verify(CLAIM,strict=True)
        self.assertEqual(r['summary']['coverage'],0)
        self.assertEqual(r['claims'][0]['domains'],['nasa.gov'])

    def test_multisource(self):
        r=client.post('/api/verify',json=dict(text=CLAIM,mode='bundle',strict=True,references=REFS)).json()
        self.assertEqual(r['claims'][0]['verdict'],'Supported')
        self.assertEqual(len(r['claims'][0]['domains']),2)

    def test_conflicting_passages(self):
        r=verify(CLAIM,mode='bundle',references=[REFS[0],dict(text='Mars has no moons.',url='https://example.net/x')])
        self.assertEqual(r['claims'][0]['verdict'],'Uncertain')
        self.assertIn('conflict',r['claims'][0]['reason'])

    def test_same_website(self):
        r=verify(CLAIM,mode='bundle',strict=True,references=[REFS[0],dict(REFS[1],url='https://b.example.org/page')])
        self.assertEqual(r['claims'][0]['verdict'],'Uncertain')

    def test_copy_under_two_urls(self):
        r=verify(CLAIM,mode='bundle',strict=True,references=[REFS[0],dict(REFS[0],url='https://example.net/x')])
        self.assertEqual(r['claims'][0]['verdict'],'Uncertain')

    def test_bad_references(self):
        for refs in [[],[dict(text='')],REFS*4]:
            self.assertEqual(client.post('/api/verify',json=dict(text=CLAIM,mode='bundle',references=refs)).status_code,422)

    def test_provider_outage(self):
        import httpx
        with patch('httpx.Client.get',side_effect=httpx.ConnectError('offline')):
            r=verify(CLAIM,'discover')
        self.assertEqual(r['claims'][0]['verdict'],'Supported')
        self.assertEqual(r['external_requests'],4)
        self.assertTrue(all(e['status']=='unavailable' for e in r['telemetry']['requests']))

    def test_leads_cannot_vote(self):
        links=[dict(title='Council approves metro line',date='',source='Test',url='https://example.org')]
        with patch('app.pipeline.discover',return_value=([],links,dict(requests=[],queries=[]))):
            r=verify('Council approves metro line','discover')['claims'][0]
            self.assertTrue(r['related'])
            self.assertEqual(r['verdict'],'Uncertain')

    def test_online_limit(self):
        with self.assertRaises(ValueError):
            verify('Sentence. '*4,mode='discover')

    def test_geography(self):
        r=verify('The capital of India is New Delhi. The capital of India is Mumbai.')
        self.assertEqual([c['verdict'] for c in r['claims']],['Supported','Refuted'])

    def test_image_distance(self):
        raw=(ROOT/'samples/mars.png').read_bytes()
        r=client.post('/api/compare',files={'first':('a.png',raw),'second':('b.png',raw)}).json()
        self.assertEqual(r['distance'],0)
        self.assertTrue(r['identical_bytes'])

    def test_simple_image_notice(self):
        buf=BytesIO()
        Image.new('RGB',(100,100),'white').save(buf,'PNG')
        r=client.post('/api/compare',files={'first':('a.png',buf.getvalue()),'second':('b.png',buf.getvalue())})
        self.assertTrue(r.json()['low_detail'])

    def test_invalid_compare(self):
        self.assertEqual(client.post('/api/compare',files={'first':('a.png',b'not a photo'),'second':('b.png',b'bad')}).status_code,422)

    def test_live_headline_metadata(self):
        with patch('httpx.stream') as stream:
            r=stream.return_value.__enter__.return_value
            r.headers={'content-type':'text/html'}
            r.iter_text.return_value=['<head><title>City announces budget</title><meta name="description" content="A short description."></head>']
            self.assertEqual(client.post('/api/import',json={'url':'https://www.bbc.com/news'}).json()['description'],'A short description.')
