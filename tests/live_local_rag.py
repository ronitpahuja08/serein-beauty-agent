"""Exercise local browser API; record behaviour, not independent accuracy."""
import json,sys,time,re
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]
CASES=[('supported','What does salicylic acid do?'),('supported','How do I choose a suncreen?'),
 ('supported','Does unscented mean fragrance-free?'),('supported','What helps with dandruff?'),
 ('unsupported','Is coconut oil a good sunscreen?'),('unsupported','Does toothpaste cure pimples overnight?'),
 ('unsupported','Who won the football world cup?'),('unsupported','What perfume lasts exactly 48 hours on me?')]
rows=[]
for kind,q in CASES:
 start=time.monotonic()
 response=requests.post('http://127.0.0.1:8502/api/chat',json={'message':q,'profile':{'name':'Test Shopper','age':'22'}},timeout=90)
 data=response.json();data.pop('token',None)
 text=data.get('text','');refs=re.findall(r'\[(\d+)\]',text)
 refusal=any(x in text.lower() for x in ('sources cannot','could not find enough','do not answer that question','sources do not cover','i can help with skincare and beauty shopping','i can help with beauty and personal care shopping'))
 fallback=any(x in text.lower() for x in ('source excerpt','source instead','closest source says'))
 passed=(refusal if kind=='unsupported' else bool(refs) and bool(data.get('sources')) and not refusal and not fallback)
 rows.append({'kind':kind,'query':q,'status':response.status_code,'pass':passed,'fallback':fallback,'seconds':round(time.monotonic()-start,2),**data})
 print('PASS' if passed else 'FAIL',q,text[:220],flush=True)
(ROOT/'evaluation/live-local-rag.json').write_text(json.dumps({'note':'Local Ollama web path. Developer-authored behaviour checks; not human-audited factual accuracy or Gemini/Vercel validation.','model':'qwen2.5:3b','passed':sum(r['pass'] for r in rows),'total':len(rows),'cases':rows},indent=2))
