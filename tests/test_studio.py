import unittest
from unittest.mock import patch, Mock
import httpx
from fastapi.testclient import TestClient
from app.main import api
from app import studio, languages
from app.collectors import research
from packs import ROOT, ready
from scripts.language_check import CASES

client=TestClient(api)


def upload(endpoint,filename,**fields):
    data=(ROOT/'samples'/filename).read_bytes()
    return client.post('/api/'+endpoint,files={'file':(filename,data)},data=fields)


class StudioTests(unittest.TestCase):
    def test_detect_fixtures(self):
        for language,claims in CASES.items():
            for claim in claims:
                with self.subTest(language=language,claim=claim):
                    result=client.post('/api/detect',json={'text':claim})
                    self.assertEqual(result.json()['language'],language)

    def test_partial_input(self):
        for text in ('', '123 !', 'A'):
            self.assertEqual(client.post('/api/detect',json=dict(text=text)).status_code,422)

    def test_local_detection(self):
        with patch('httpx.Client.get',side_effect=AssertionError),patch('httpx.post',side_effect=AssertionError):
            self.assertEqual(studio.detect('The capital of India is New Delhi.')['language'],'eng_Latn')

    @unittest.skipUnless(languages.enabled(),'requires the NLLB weights')
    def test_cross_language_auto(self):
        result=client.post('/api/verify',json=dict(text='मंगल ग्रह के दो चंद्रमा हैं।',language='auto',
             mode='bundle',evidence_language='auto',references=[dict(text='Marte tiene dos lunas llamadas Fobos y Deimos.')])).json()
        self.assertEqual(result['translation']['language'],'hin_Deva')
        self.assertEqual(result['translation']['passages'][0]['language'],'spa_Latn')
        self.assertEqual(result['claims'][0]['verdict'],'Supported')

    def test_pdf(self):
        rows=upload('pdf','reference.pdf').json()['items']
        self.assertEqual(len(rows),4)
        self.assertEqual(rows[1]['page'],1)
        self.assertIn('Phobos',rows[1]['text'])

    def test_media_validation(self):
        for endpoint in ('pdf','clip'):
            self.assertEqual(upload(endpoint,'mars.png').status_code,422)
        self.assertEqual(upload('inspect','reference.pdf').status_code,422)

    @unittest.skipUnless(ready('asr'),'requires local speech model')
    def test_speech(self):
        for f,n in [('spoken.wav',0),('briefing.mp4',3)]:
            result=upload('clip',f).json()
            self.assertIn('India',' '.join(s['text'] for s in result['segments']))
            self.assertEqual(len(result['frames']),n)

    def test_document_ranking(self):
        passages=[dict(text=r['text']) for r in upload('pdf','reference.pdf').json()['items']]
        hits=client.post('/api/rank',json=dict(text='Mars has two moons.',language='auto',passages=passages)).json()['hits']
        self.assertEqual(hits[0]['index'],1)
        self.assertEqual([r['hybrid'] for r in hits],sorted([r['hybrid'] for r in hits],reverse=True))

    def test_document_limits(self):
        for rows in ([],[dict(text=' ')]*2,[dict(text='hello')]*41):
            self.assertEqual(client.post('/api/rank',json=dict(text='test',passages=rows)).status_code,422)

    def test_research_consent(self):
        with patch.object(research,'investigate',side_effect=AssertionError):
            r=client.post('/api/research',json=dict(text='Moon',providers=['gdelt']))
            self.assertEqual(r.status_code,422)
        with patch.object(research,'reverse',side_effect=AssertionError):
            self.assertEqual(upload('inspect','mars.png',web=True).status_code,422)

    def test_provider_failure(self):
        with patch.object(research,'key',return_value=''),patch('httpx.Client.get',side_effect=httpx.ConnectError('offline')):
            r=research.investigate('India',['gdelt','brave','factcheck'])
            self.assertEqual(r['status'],dict(gdelt='unavailable',brave='key missing',factcheck='key missing'))

    def test_mock_search(self):
        c=Mock()
        c.get.return_value.raise_for_status.return_value.json.return_value={
            'claims':[{'claimReview':[dict(url='https://news.example/item',title='Claim review',textualRating='False')]}],
            'web':{'results':[dict(url='https://news.example/item',title='Report')]},
            'articles':[dict(url='https://news.example/item',title='Coverage')],
            'search':[dict(id='Q42',label='Item')]}
        with patch.object(research,'key',return_value='placeholder'):
            for name in research.NAMES:
                r=research.lookup(c,name,'India')
                self.assertTrue(r[0]['url'].startswith('https://'))
                self.assertNotIn('placeholder',str(r))
                self.assertNotIn('verdict',r[0])

    def test_inspection(self):
        r=upload('inspect','mars.png').json()
        self.assertIn('status',r['credentials'])
        self.assertNotIn('verdict',r)
        self.assertNotIn('matches',r)

    def test_simulated_reverse(self):
        with patch.object(research,'key',return_value='placeholder'),patch('httpx.post') as post:
            post.return_value.raise_for_status.return_value.json.return_value={'responses':[{'webDetection':{
                'pagesWithMatchingImages':[{'url':'https://example.org/picture'}]}}]}
            result=upload('inspect','mars.png',web=True,consent=True).json()
            self.assertEqual(result['matches'][0]['url'],'https://example.org/picture')
            self.assertNotIn('placeholder',str(result))

    @unittest.skipUnless(ready('synthetic'),'requires experimental classifier')
    def test_score_is_separate(self):
        r=upload('inspect','mars.png',face=True).json()
        self.assertTrue(0<=r['experimental_face_score']<=1)
        self.assertNotIn('verdict',r)
