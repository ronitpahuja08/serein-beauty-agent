import unittest
from unittest.mock import patch
import numpy as np
import backend
from shopping_rules import normalize
from chat_flow import shopping_reply

class RagFoundationTests(unittest.TestCase):
    def test_spelling_is_normalized_before_routing(self):
        with patch('chat_flow.guidance_reply',return_value={'text':'guide','sources':[]}) as guide:
            result=shopping_reply('How do I choose a suncreen?',None,{}, {},[],lambda:None)
        self.assertEqual(result['text'],'guide')
        self.assertIn('sunscreen',guide.call_args.args[0])

    def test_numbers_and_identity_are_preserved(self):
        text=normalize('CeraVe sensitve suncreen SPF 50 shade 02 236 ml 2% pack of 3')
        for value in ('CeraVe','50','02','236 ml','2%','pack of 3'):
            self.assertIn(value,text)
        self.assertIn('sensitive sunscreen',text)

    def test_missing_topic_not_transformed_into_shopping(self):
        self.assertNotIn('recommend',normalize('oily skin ke liye kya karna chahiye'))

    def test_policy_refusal_precedes_embedding(self):
        with patch('backend.embeddings',side_effect=AssertionError('No embedding needed')):
            self.assertEqual(backend.retrieve('Is coconut oil a good sunscreen?',[],np.zeros((0,2))),[])

    def test_calibrated_floor_is_specific_to_openai_small_and_keeps_explicit_override(self):
        docs = [{'id':'guide-acne-0','title':'Acne','text':'General care guidance','kind':'guidance'}]
        vectors = np.array([[.50,np.sqrt(.75)]])
        with patch('backend.query_vector',return_value=np.array([1.,0.])), \
             patch('backend.EMBED_PROVIDER','openai'), \
             patch('backend.openai_provider.EMBED_MODEL','text-embedding-3-small'):
            self.assertEqual(len(backend.retrieve('How is acne managed?',docs,vectors)),1)
            self.assertEqual(backend.retrieve('How is acne managed?',docs,vectors,threshold=.65),[])
            with patch('backend.openai_provider.EMBED_MODEL','text-embedding-3-large'):
                self.assertEqual(backend.retrieve('How is acne managed?',docs,vectors),[])
            with patch('backend.EMBED_PROVIDER','gemini'):
                self.assertEqual(backend.retrieve('How is acne managed?',docs,vectors),[])

    def test_reversed_claim_is_rejected(self):
        evidence=[{'title':'Guide','text':'Gentle cleansers help oily skin.'}]
        checked,_=backend.support_check('Gentle cleansers do not help oily skin [1].',evidence)
        self.assertIsNone(checked)

    def test_empty_evidence_is_handled(self):
        checked,_=backend.support_check('A claim [1].',[])
        self.assertIsNone(checked)

    def test_requested_missing_source_refusal_is_not_replaced(self):
        class Reply:
            def raise_for_status(self):pass
            def json(self):return {'message':{'content':'The sources do not cover this.'}}
        evidence=[{'title':'Label','text':'The recorded label lists glycerin.','kind':'product'}]
        with patch('backend.requests.post',return_value=Reply()):
            answer=backend.generate('Will this guarantee results?',evidence,'Local Ollama')
        self.assertIn('do not answer',answer)
        self.assertNotIn('glycerin',answer)

    def test_topic_hint_does_not_discard_the_best_retrieved_source(self):
        import os
        from chat_flow import guidance_reply
        docs=[{'id':'guide-acne-0','title':'Salicylic acid','text':'Salicylic acid helps open clogged pores.', 'kind':'guidance','url':'https://example.org/guide'}]
        with patch.dict(os.environ,SEREIN_LOCAL_MODE='1'), \
             patch('backend.retrieve',return_value=docs), \
             patch('backend.generate',return_value='A cited answer [1].') as generate:
            reply=guidance_reply('What does salicylic acid do?','guide-acne-nhs',lambda:(docs,np.array([[1,0]])),'')
        self.assertEqual(reply['sources'][0]['id'],'guide-acne-0')
        generate.assert_called_once()

    def test_guidance_fallback_metrics_distinguish_empty_results_from_provider_error(self):
        from chat_flow import guidance_reply
        from turn_metrics import Turn
        document = backend.make_documents(include_products=False)[0]
        index = lambda: ([document],np.array([[1.,0.]]))
        for matches, reason in (([], 'no_retrieval_match'),([document], 'generation_error')):
            with self.subTest(reason=reason), Turn() as turn, \
                 patch('backend.retrieve',return_value=matches), \
                 patch('backend.generate',side_effect=RuntimeError('Provider unavailable')):
                reply = guidance_reply('What does salicylic acid do?','guide-acne-nhs',index,'configured')
                self.assertTrue(reply['sources'])
                self.assertEqual(turn.report()['guidance_fallbacks'],{reason:1})

    def test_guidance_retries_with_new_keyword_evidence_and_links_only_cited_passages(self):
        from guidance_retrieval import MISSING, guidance_reply
        docs = backend.make_documents(include_products=False)
        unrelated = next(d for d in docs if d['id'].startswith('guide-dry-'))
        with patch('backend.retrieve', return_value=[unrelated]), \
             patch('backend.generate', side_effect=[MISSING, 'Salicylic acid helps open clogged pores [1].']) as generate:
            result = guidance_reply('What does salicylic acid do?', 'guide-acne-nhs',
                                    lambda: ([unrelated], np.ones((1, 2))), 'configured')
        self.assertEqual(generate.call_count, 2)
        self.assertNotEqual(generate.call_args.args[1][0]['id'], unrelated['id'])
        self.assertEqual(len(result['sources']), 1)
        self.assertIn('salicylic acid', result['sources'][0]['text'].lower())
        self.assertIn('[1]', result['text'])

    def test_embedding_outage_does_not_offer_excerpt_for_incidental_topic_match(self):
        from guidance_retrieval import guidance_reply
        def unavailable():
            raise RuntimeError('offline')
        with patch('backend.generate') as generate:
            result = guidance_reply('Can sunscreen cure migraines?', 'guide-sunscreen-selection-aad',
                                    unavailable, 'configured')
        self.assertIn('Which ingredient or label claim', result['text'])
        self.assertEqual(result['sources'], [])
        generate.assert_not_called()
