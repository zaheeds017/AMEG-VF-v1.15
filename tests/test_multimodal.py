import io
import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from app.main import api, tesseract
from app import languages
from packs import ready, ROOT

client = TestClient(api)
PHOTO = (ROOT/'samples/mars.png').read_bytes()
TEL = 'భారతదేశ రాజధాని న్యూఢిల్లీ.'


def submit(text,lang='eng_Latn',image=PHOTO,**options):
    data={'payload':json.dumps(dict(text=text,language=lang,**options)),'alternative':'A city bus.'}
    return client.post('/api/multimodal',data=data,files={'file':('sample.png',image)})


class Multimodal(unittest.TestCase):
    def test_catalog(self):
        catalog=client.get('/api/languages').json()['languages']
        self.assertEqual(len(catalog),202)
        self.assertEqual(len({x[:3] for x in catalog}),196)
        self.assertEqual(sum(bool(v['ocr']) for v in catalog.values()),20)
        self.assertEqual(catalog['tel_Telu']['ocr'],'tel')

    def test_unsupported(self):
        self.assertEqual(client.post('/api/verify',json={'language':'bogus','text':'News.'}).status_code,422)
        with patch('app.main.tesseract',return_value='tesseract'):
            result=client.post('/api/ocr',files={'file':('pic.png',PHOTO)},data={'language':'bad'})
            self.assertEqual(result.status_code,422)

    def test_blank_translation(self):
        r=client.post('/api/translate',json=dict(language='tel_Telu',text='  '))
        self.assertEqual(r.status_code,422)

    def test_no_pack(self):
        with patch('app.languages.enabled',return_value=False):
            languages.translator.cache_clear()
            result=client.post('/api/verify',json=dict(text=TEL,language='tel_Telu'))
            self.assertEqual(result.status_code,422)
            self.assertIn('requirements-multilingual',result.text)

    def test_visual_constraints(self):
        self.assertEqual(submit('A photo.',image=b'not-a-photo').status_code,422)
        self.assertEqual(submit('Mars is red. Mars has rings.').status_code,422)

    def test_image_does_not_vote(self):
        with patch('app.vision.compare_captions',return_value={'captions':[{'cosine':.99},{'cosine':.2}]}):
            r=submit('The council approved a bridge.').json()
            self.assertEqual(r['summary']['Uncertain'],1)
            self.assertIn('visual',r)
            self.assertEqual(r['external_requests'],0)

    def test_preview_english(self):
        r=client.post('/api/translate',json={'text':'The sky is blue.','language':'eng_Latn'})
        self.assertEqual(r.json()['claims'][0]['english'],'The sky is blue.')

    def test_split_translation(self):
        with patch('app.languages.translate',return_value=['One claim. Two claims.']):
            r=client.post('/api/verify',json=dict(text=TEL,language='tel_Telu'))
            self.assertEqual(r.status_code,422)

    def test_numeric_preservation(self):
        self.assertEqual(languages.digits('१२ apples'),languages.digits('12 apples'))

    @unittest.skipUnless(ready('ocr') and tesseract(),'optional script data')
    def test_script_ocr(self):
        for code,fragment in [('hin_Deva','मंगल'),('tel_Telu','రాజధాని'),('tam_Taml','தலைநகரம்')]:
            img=(ROOT/'samples'/(code+'.png')).read_bytes()
            r=client.post('/api/ocr',data={'language':code},files={'file':('pic.png',img)})
            self.assertIn(fragment,r.json()['text'])

    @unittest.skipUnless(languages.enabled(),'optional translation model')
    def test_telugu_and_hindi(self):
        with patch('httpx.post',side_effect=AssertionError):
            r=client.post('/api/verify',json=dict(text=TEL,language='tel_Telu')).json()
            self.assertEqual(r['translation']['claims'][0]['original'],TEL)
            self.assertEqual(r['claims'][0]['verdict'],'Supported')
            r=client.post('/api/verify',json=dict(text='मंगल ग्रह के दो चंद्रमा हैं।',language='hin_Deva',
                mode='bundle',references=[dict(text='Marte tiene dos lunas llamadas Fobos y Deimos.',language='spa_Latn')])).json()
            e=r['claims'][0]['evidence'][0]
            self.assertIn('Marte',e['original_text'])
            self.assertIn('Mars',e['text'])
            self.assertEqual(r['claims'][0]['verdict'],'Supported')

    @unittest.skipUnless(ready('clip'),'optional CLIP model')
    def test_clip(self):
        r=submit('Mars has two moons.').json()
        self.assertEqual(len(r['visual']['captions']),2)
        self.assertTrue(all(-1<=a['cosine']<=1 for a in r['visual']['captions']))
        self.assertEqual(r['claims'][0]['verdict'],'Supported')
