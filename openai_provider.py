"""Small server-only OpenAI adapter. Never log credentials or provider bodies."""
import os
import requests
from turn_metrics import call

MODEL = os.getenv('OPENAI_MODEL', 'gpt-4.1-mini')
EMBED_MODEL = os.getenv('OPENAI_EMBED_MODEL', 'text-embedding-3-small')

def enabled():
    choice = os.getenv('AI_PROVIDER', '').strip().lower()
    return choice == 'openai' or (not choice and bool(os.getenv('OPENAI_API_KEY','').strip()))

def headers():
    key = os.getenv('OPENAI_API_KEY','').strip()
    if not key: raise RuntimeError('Configure OPENAI_API_KEY on the server.')
    return {'Authorization':'Bearer '+key, 'Content-Type':'application/json'}

def text(system, prompt, image=None, max_tokens=800):
    content = [{'type':'input_text','text':prompt}]
    if image: content.append({'type':'input_image','image_url':image})
    response = call(requests.post,'https://api.openai.com/v1/responses',headers=headers(),timeout=30,
        json={'model':MODEL,'instructions':system,'input':[{'role':'user','content':content}],
              'max_output_tokens':max_tokens,'store':False})
    response.raise_for_status()
    body = response.json()
    if not isinstance(body,dict) or body.get('status') != 'completed':
        raise RuntimeError('OpenAI did not complete the answer. Please retry.')
    parts = []
    for item in body.get('output',[]):
        if not isinstance(item,dict) or item.get('type') != 'message': continue
        for part in item.get('content',[]):
            if part.get('type') == 'refusal': raise RuntimeError('The provider declined this request.')
            if part.get('type') == 'output_text' and isinstance(part.get('text'),str): parts.append(part['text'])
    answer = '\n'.join(parts).strip()
    if not answer: raise RuntimeError('OpenAI returned no answer.')
    return answer

def embeddings(texts):
    inputs = []
    for value in texts:
        prefix, separator, content = value.partition(': ')
        inputs.append(content if separator and prefix in ('search_query','search_document') else value)
    response = call(requests.post,'https://api.openai.com/v1/embeddings',headers=headers(),timeout=30,
        json={'model':EMBED_MODEL,'input':inputs,'encoding_format':'float'})
    response.raise_for_status()
    try:
        rows = response.json()['data']
        if len(rows) != len(inputs) or sorted(x['index'] for x in rows) != list(range(len(inputs))): raise ValueError()
        return [row['embedding'] for row in sorted(rows,key=lambda x:x['index'])]
    except (KeyError,TypeError,ValueError) as exc:
        raise RuntimeError('OpenAI returned invalid embeddings.') from exc
