import unittest
from unittest.mock import patch
import requests
import backend
from retrieval_rerank import rerank
from turn_metrics import Turn, repair_budget_available

class EvidenceImprovementsTests(unittest.TestCase):
    def row(self,i,text,url):
        return {'id':str(i),'title':'Guide','text':text,'url':url,'kind':'guidance','score':.5}

    def test_diversity_preserves_first_and_does_not_repeat_identical_text(self):
        rows=[self.row(1,'Gentle cleanser for acne.','a'),self.row(2,'Different acne care advice.','a'),
              self.row(3,'More advice for acne.','a'),self.row(4,'Sun protection for acne marks.','b'),
              self.row(5,'Gentle cleanser for acne.','c')]
        result=rerank('acne',rows,3)
        self.assertEqual(result[0]['id'],'1')
        self.assertIn('b',[d['url'] for d in result])
        self.assertEqual(len({d['text'] for d in result}),len(result))
        self.assertTrue(all(d['id'] in {r['id'] for r in rows} for d in result))

    def test_repair_is_bounded_and_rechecked(self):
        evidence=[self.row(1,'Gentle cleansers help oily skin.','a')]
        with patch('openai_provider.text',side_effect=['Cleansers cost 999 rupees [1].','Gentle cleansers help oily skin [1].']) as model:
            reply=backend.generate('How do cleansers help oily skin?',evidence,'OpenAI')
        self.assertEqual(model.call_count,2)
        self.assertNotIn('999',reply)
        self.assertIn('[1]',reply)
        for second in ('Cleansers cost 999 rupees [1].',requests.Timeout()):
            with patch('openai_provider.text',side_effect=['Cleansers cost 999 rupees [1].',second]) as model:
                reply=backend.generate('How do cleansers help oily skin?',evidence,'OpenAI')
            self.assertEqual(model.call_count,2)
            self.assertIn('closest retrieved source',reply)

    def test_repair_never_runs_when_deadline_near(self):
        with Turn(seconds=1), patch('openai_provider.text',return_value='Cleansers cost 999 rupees [1].') as model:
            self.assertFalse(repair_budget_available())
            backend.generate('Explain cleansers',[self.row(1,'Gentle cleansers help oily skin.','a')],'OpenAI')
            self.assertEqual(model.call_count,1)

    def test_guidance_retry_owner_does_not_trigger_nested_repairs(self):
        with patch('openai_provider.text',return_value='Cleansers cost 999 rupees [1].') as model:
            result=backend.generate('Explain cleansers',[self.row(1,'Gentle cleansers help oily skin.','a')],'OpenAI',allow_excerpt=False)
        self.assertIsNone(result)
        self.assertEqual(model.call_count,1)
