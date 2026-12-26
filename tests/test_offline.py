import unittest
from unittest.mock import patch
from app.pipeline import verify
from app.verification import offline
from app.collectors.sources import identity


class EvidenceChecks(unittest.TestCase):
    def test_missing_weights(self):
        with patch.object(offline,'installed',return_value=False):
            with self.assertRaisesRegex(ValueError,'--extended'):
                verify('Mars has rings.',engine='deberta')

    def test_registrable_domain(self):
        self.assertEqual(offline.domain('abc.news.co.uk'),offline.domain('def.news.co.uk'))
        self.assertIsNone(offline.domain('co.uk'))
        self.assertIsNone(offline.domain('127.0.0.1'))

    def test_reprinted_article(self):
        text='The national railway operator reports the first train departed at nine this morning.'
        rows=[dict(url='https://one.org/news',stance='supports',text=text),
              dict(url='https://two.org/news',stance='supports',text='Update. '+text)]
        self.assertEqual(offline.distinct_sources(rows,identity),['one.org'])
        self.assertTrue(rows[1]['duplicate_source'])

    def test_models_disagree(self):
        with patch.object(offline,'installed',return_value=True), patch.object(offline,'predict',return_value=[dict(supports=.001,neutral=.001,refutes=.998)]):
            row=verify('Mars has two moons.',mode='passage',passage='Mars has two moons called Phobos and Deimos.',engine='consensus')['claims'][0]
            self.assertEqual(row['verdict'],'Uncertain')
            self.assertEqual(row['evidence_basis'],'conflict')

    @unittest.skipUnless(offline.installed(),'optional DeBERTa weights missing')
    def test_live_cpu(self):
        from scripts.compare_offline import replay
        text='Mars has two moons.'
        passage='Mars has two moons called Phobos and Deimos.'
        base=verify(text,mode='passage',passage=passage)
        labels=replay(base['claims'])
        for engine in ['deberta','consensus']:
            row=verify(text,mode='passage',passage=passage,engine=engine)['claims'][0]
            self.assertEqual(row['verdict'],labels[engine])
            self.assertEqual(row['verdict'],'Supported')
