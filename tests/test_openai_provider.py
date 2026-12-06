import os
import unittest
from unittest.mock import patch, Mock
import numpy as np
import backend
import openai_provider
import catalog
from chat_flow import shopping_reply

class OpenAIProviderTests(unittest.TestCase):
    def response(self, body):
        return Mock(json=lambda:body, raise_for_status=lambda:None)

    @patch.dict(os.environ, {'OPENAI_API_KEY':'test-only','AI_PROVIDER':'openai'})
    def test_response_and_image_payload(self):
        body={'status':'completed','output':[{'type':'reasoning'}, {'type':'message','content':[{'type':'output_text','text':'Grounded answer [1].'}]}]}
        with patch('openai_provider.call',return_value=self.response(body)) as send:
            self.assertEqual(openai_provider.text('Sources only','Question',image='data:image/jpeg;base64,eA=='),'Grounded answer [1].')
        payload=send.call_args.kwargs['json']
        self.assertFalse(payload['store'])
        self.assertEqual(payload['input'][0]['content'][1]['type'],'input_image')

    @patch.dict(os.environ, {'OPENAI_API_KEY':'test-only'})
    def test_rejects_empty_incomplete_and_refusal(self):
        for body in ({'status':'incomplete','output':[]}, {'status':'completed','output':[]},
                     {'status':'completed','output':[{'type':'message','content':[{'type':'refusal'}]}]}):
            with patch('openai_provider.call',return_value=self.response(body)),self.assertRaises(RuntimeError):
                openai_provider.text('system','query')

    @patch.dict(os.environ, {'OPENAI_API_KEY':'test-only'})
    def test_embedding_order_and_validation(self):
        body={'data':[{'index':1,'embedding':[0,1]},{'index':0,'embedding':[1,0]}]}
        with patch('openai_provider.call',return_value=self.response(body)),patch.object(backend,'EMBED_PROVIDER','openai'):
            np.testing.assert_equal(backend.embeddings(['search_document: one','search_query: two']),[[1,0],[0,1]])
        with patch('openai_provider.call',return_value=self.response({'data':[]})), self.assertRaises(RuntimeError):
            openai_provider.embeddings(['one'])

    def test_screenshot_question_answers_supported_part_after_shampoo(self):
        products=catalog.enrich(backend.read_data('products.json'))
        state={'beauty_category':'shampoo','recent_category':{'type':'shampoo'}}
        docs=backend.make_documents(include_products=False)
        evidence=[d for d in docs if 'acne' in d['id']][:2]
        question='I have grade 2 acne and am facing acne marks. What should I use? How to improve it? At what intervals?'
        with patch('backend.retrieve',return_value=evidence),patch('backend.generate',return_value='Gently wash up to twice daily [1].') as generate:
            reply=shopping_reply(question,None,state,{'name':'Demo','age':'25'},products,lambda:(docs,np.ones((len(docs),2))),key='fake')
        self.assertIn('general care',reply['text'])
        self.assertIn('personalised treatment schedule',reply['text'])
        self.assertIn('Gently wash',reply['text'])
        self.assertTrue(reply['sources'])
        self.assertNotIn('beauty_category',state)
        self.assertNotIn('grade 2',generate.call_args.args[0])

    def test_no_key_still_offers_cited_excerpt_without_treatment_plan(self):
        products=catalog.enrich(backend.read_data('products.json'))
        reply=shopping_reply('I have grade 2 acne and acne marks. What should I use at what intervals?',None,{}, {},products,lambda:(_ for _ in ()).throw(RuntimeError('offline')))
        self.assertTrue(reply['sources'])
        self.assertIn('closest source excerpt',reply['text'])
        self.assertIn('personalised treatment schedule',reply['text'])

if __name__=='__main__': unittest.main()
