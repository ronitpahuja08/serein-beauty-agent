import sys, unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
class BackendTests(unittest.TestCase):
 def test_chunks_overlap_and_cover_end(self):
  parts=backend.chunks('x'*1300,700,100);self.assertEqual([len(p) for p in parts],[700,700]);self.assertEqual(parts[0][-100:],parts[1][:100])
 def test_exact_ingredient_unknown_is_not_absence(self):
  self.assertIn('does not prove',backend.ingredient_check('Aqua, glycerin','fragrance'))
  self.assertIn('appears',backend.ingredient_check('Aqua, glycerin','glycerin'))
 def test_retrieve_deduplicates_product_and_rejects_low_scores(self):
  docs=[{'id':'a-1','product_id':'a','text':'one'},{'id':'a-2','product_id':'a','text':'two'},{'id':'b','text':'three'}]
  vectors=np.array([[1,0],[.9,.1],[-1,0]],dtype=np.float32)
  with patch.object(backend,'embeddings',return_value=np.array([[1.,0.]],dtype=np.float32)):
   result=backend.retrieve('x',docs,vectors,k=3)
  self.assertEqual(len(result),1);self.assertEqual(result[0]['id'],'a-1')
 def test_no_evidence_does_not_call_llm(self):
  with patch('backend.requests.post',side_effect=AssertionError('network should not be called')):
   self.assertIn('could not find',backend.generate('query',[]))
 def test_budget_request_never_invents_live_offers(self):
  evidence=[{'text':'A product label','kind':'product'}]
  answer=backend.generate('Find a cleanser under 500 rupees',evidence,'Local Ollama')
  self.assertIn('cannot verify live prices',answer)
 def test_urgent_eye_symptoms_not_hidden_by_missing_evidence(self):
  answer=backend.generate('I have a painful rash around my eye, diagnose me',[])
  self.assertIn('urgent care',answer)
 def test_uncited_generation_falls_back_to_source(self):
  class Response:
   def raise_for_status(self): pass
   def json(self): return {'message': {'content': 'An unreferenced answer'}}
  evidence=[{'title':'Guide','url':'https://example.org','text':'Supported source text','kind':'guidance'}]
  with patch('backend.requests.post',return_value=Response()):
   answer=backend.generate('What is this?',evidence,'Local Ollama')
  self.assertIn('closest retrieved source',answer)
  self.assertIn('Supported source text',answer)
 def test_gemini_key_is_sent_as_header(self):
  class Response:
   ok=True
   def json(self): return {'candidates':[{'content':{'parts':[{'text':'Gentle cleansers help oily skin [1].'}]}}]}
  evidence=[{'title':'Guide','url':'https://example.org','text':'Gentle cleansers help oily skin.','kind':'guidance'}]
  with patch('backend.requests.post',return_value=Response()) as mock:
   answer=backend.generate('Explain this',evidence,'Gemini',gemini_key='test-key')
  self.assertEqual(mock.call_args.kwargs['headers']['x-goog-api-key'],'test-key')
  self.assertNotIn('test-key',mock.call_args.args[0]);self.assertEqual(answer,'Gentle cleansers help oily skin [1].')
 def test_alternatives_do_not_match_on_generic_beauty_only(self):
  target={'id':'1','categories':'Beauty, Cleansers'}
  items=[target,{'id':'2','categories':'Beauty'},{'id':'3','categories':'Beauty, Cleansers'}]
  self.assertEqual([p['id'] for p,_ in backend.similar_products(target,items)],['3'])
 def test_label_ocr_request_is_explicit_and_keyed(self):
  class Response:
   ok=True
   def json(self): return {'candidates':[{'content':{'parts':[{'text':'Aqua, Glycerin'}]}}]}
  with patch('backend.requests.post',return_value=Response()) as mock:
   text=backend.extract_label_with_gemini(b'image','image/jpeg','test-key')
  self.assertEqual(text,'Aqua, Glycerin')
  self.assertEqual(mock.call_args.kwargs['headers']['x-goog-api-key'],'test-key')
  self.assertNotIn('test-key',mock.call_args.args[0])
 def test_chunk_fields_and_sources(self):
  docs=backend.make_documents();self.assertGreater(len(docs),5)
  self.assertTrue(all(d['url'].startswith('https://') for d in docs))
 def test_grouped_citations_are_normalised(self):
  self.assertEqual(backend.normalise_citations('Rinse and pat dry [1, 2].'),'Rinse and pat dry [1] [2].')
  self.assertEqual(backend.normalise_citations('Use sunscreen [1], [3].'),'Use sunscreen [1] [3].')
  ev=[{'title':'Washing','text':'Wash your face with warm water and a mild cleanser, then rinse and pat dry.'}]
  text,info=backend.support_check('Wash your face with warm water and a mild cleanser, then rinse and pat dry [1, 2].',ev)
  self.assertEqual(info['supported'],1);self.assertNotIn('[1, 2]',text);self.assertNotIn('[2]',text)
 def test_not_covered_reply_with_citations_returns_excerpt(self):
  ev=[{'title':'Dry skin','text':'Stop using products that contain retinoids if your skin is very dry.','kind':'guidance'}]
  class Response:
   def raise_for_status(self):pass
   def json(self):return {'message':{'content':'The sources do not cover this [1], [2], [3].'}}
  with patch('backend.requests.post',return_value=Response()):
   out=backend.generate('Is retinol bad for very dry skin?',ev,provider='Local Ollama')
  self.assertIn('do not answer that question directly',out);self.assertIn('retinoids',out)
if __name__=='__main__':unittest.main()
