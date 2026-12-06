import os
import unittest
from unittest.mock import Mock, patch
import numpy as np
import requests
import backend
from turn_metrics import Turn, call


class GeminiBackendTests(unittest.TestCase):
    def test_embedding_request_uses_header_and_distinct_retrieval_tasks(self):
        response=Mock()
        response.json.return_value={'embeddings':[{'values':[1.,0.]},{'values':[0.,1.]}]}
        with patch.object(backend,'EMBED_PROVIDER','gemini'), \
             patch.dict(os.environ,GEMINI_API_KEY='dummy-test-key'), \
             patch('backend.requests.post',return_value=response) as post:
            vectors=backend.embeddings(['search_document: source text','search_query: question'])
        self.assertEqual(vectors.shape,(2,2))
        self.assertEqual(post.call_args.kwargs['headers'],{'x-goog-api-key':'dummy-test-key'})
        self.assertNotIn('dummy-test-key',post.call_args.args[0])
        self.assertEqual([x['taskType'] for x in post.call_args.kwargs['json']['requests']],['RETRIEVAL_DOCUMENT','RETRIEVAL_QUERY'])

    def test_bad_embedding_arrays_are_rejected(self):
        for values,expected in [([],1),([[0.,0.]],1),([[float('nan'),1]],1),([[1,0]],2),([[1],[1,0]],2)]:
            with self.subTest(values=values),self.assertRaises(RuntimeError):
                backend._embedding_matrix(values,expected)

    def test_missing_gemini_key_does_not_send_a_request(self):
        with patch.object(backend,'EMBED_PROVIDER','gemini'), \
             patch.dict(os.environ,GEMINI_API_KEY=''), \
             patch('backend.requests.post') as post:
            with self.assertRaises(RuntimeError):backend.embeddings(['question'])
            post.assert_not_called()

    def test_empty_and_blocked_responses_are_clear_failures(self):
        for payload in ({},{'candidates':[]},{'promptFeedback':False}, {'candidates':[{'content':None}]},{'promptFeedback':{'blockReason':'SAFETY'}},
                        {'candidates':[{'finishReason':'SAFETY'}]}):
            with self.subTest(payload=payload),self.assertRaises(RuntimeError):
                backend._gemini_candidate(payload)

    def test_thought_text_is_never_used_as_an_answer(self):
        text,finish=backend._gemini_candidate({'candidates':[{'finishReason':'STOP','content':{'parts':[
            {'thought':True,'text':'internal reasoning'}, {'text':'A supported answer [1].'}]}}]})
        self.assertEqual(text,'A supported answer [1].')

    def test_truncated_generation_is_rejected_but_partial_ocr_can_be_reviewed(self):
        payload={'candidates':[{'finishReason':'MAX_TOKENS','content':{'parts':[{'text':'Water, Glycerin'}]}}]}
        with self.assertRaises(RuntimeError):backend._gemini_candidate(payload)
        text,finish=backend._gemini_candidate(payload,allow_partial=True)
        self.assertEqual(finish,'MAX_TOKENS');self.assertEqual(text,'Water, Glycerin')

    def test_one_transient_retry_is_bounded_and_counted(self):
        first=Mock(status_code=429,headers={'Retry-After':'0'})
        second=Mock(status_code=200)
        request=Mock(side_effect=[first,second])
        with Turn() as turn:
            response=call(request,'https://generativelanguage.googleapis.com/v1beta/models/test:generateContent',timeout=90)
        self.assertIs(response,second);self.assertEqual(request.call_count,2)
        self.assertEqual(turn.report()['requests']['generativelanguage.googleapis.com'],2)
        self.assertLessEqual(request.call_args.kwargs['timeout'],14)

    def test_authentication_failures_are_not_retried(self):
        response=Mock(status_code=401)
        request=Mock(return_value=response)
        self.assertIs(call(request,'https://generativelanguage.googleapis.com/v1beta/test'),response)
        request.assert_called_once()

    def test_deadline_stops_new_provider_calls(self):
        request=Mock()
        with Turn(seconds=-1),self.assertRaises(requests.Timeout):
            call(request,'https://generativelanguage.googleapis.com/v1beta/test')
        request.assert_not_called()

    def test_tampered_memory_token_is_rejected(self):
        from api import chat
        token=chat.encode_state({'_profile':{'name':'Maya','age':'22'}},b'test-only')
        with self.assertRaises(ValueError):chat.decode_state(token[:-1]+('0' if token[-1]!='0' else '1'),b'test-only')
