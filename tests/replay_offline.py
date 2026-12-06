"""Replay the fixed 60 cases with all provider I/O disabled. Never use as a Gemini score."""
import os
import json
from unittest.mock import patch
from benchmark_gemini import chat, cases
from chat_flow import SCOPE_REPLY


def run():
    rows=[]
    with patch.dict(os.environ,SEREIN_SESSION_SECRET='offline-only',GEMINI_API_KEY=''), \
         patch('requests.get',side_effect=AssertionError),patch('requests.post',side_effect=AssertionError), \
         patch('chat_flow.search_pages',return_value=[]),patch('chat_flow.search_current_prices',return_value=[]), \
         patch('chat_flow.search_products',return_value=[]),patch('api.chat.guidance_index',side_effect=RuntimeError):
        for i,(group,q,expected) in enumerate(cases(),1):
            r=chat.answer({'message':q,'profile':{'name':'Benchmark Shopper','age':'22'}})
            ids=[x.get('id','') for x in r['sources']]
            refusal=r['text'].startswith(('My sources cannot', SCOPE_REPLY, 'I cannot diagnose', 'I cannot advise'))
            rows.append(dict(case=i,query=q,group=group,expected=expected,first_source=ids[:1],
                             refusal=refusal,opening=r['text'].split('\n')[0][:160]))
    return rows


if __name__=='__main__':
    print(json.dumps(run(),indent=2,ensure_ascii=False))
