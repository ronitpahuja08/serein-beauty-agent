"""Vercel Python Function for the Serein browser chat."""
import base64
from decimal import Decimal
from functools import lru_cache
from http.server import BaseHTTPRequestHandler
import hashlib
import hmac
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / '.env')

# The deployed web chat uses hosted embeddings exclusively.
os.environ['EMBED_PROVIDER'] = 'gemini'
import numpy as np
from PIL import Image
import requests
import backend
import catalog
from chat_flow import prepare_photo, shopping_reply


@lru_cache(maxsize=1)
def products():
    return catalog.enrich(backend.read_data('products.json'))


@lru_cache(maxsize=1)
def guidance_index():
    if not os.getenv('GEMINI_API_KEY','').strip():
        raise RuntimeError('Gemini key required for hosted retrieval')
    docs = backend.make_documents(include_products=False)
    vectors = np.concatenate([
        backend.embeddings(['search_document: '+d['title']+' '+d['text'] for d in docs[i:i+20]])
        for i in range(0,len(docs),20)])
    return docs, vectors / np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-10)


def session_secret():
    # A dedicated random key is recommended. Gemini deployments can derive one
    # from their server-only API key if a separate secret has not been set.
    secret = os.getenv('SEREIN_SESSION_SECRET') or os.getenv('GEMINI_API_KEY')
    if not secret:
        raise RuntimeError('Configure SEREIN_SESSION_SECRET or GEMINI_API_KEY')
    return hashlib.sha256(('serein-state-v1:'+secret).encode()).digest()


def encode_state(state, secret):
    payload = base64.urlsafe_b64encode(json.dumps(
        {'expires':int(time.time())+3600,'state':state},default=str,separators=(',',':')).encode())
    signature = hmac.digest(secret,payload,'sha256').hex().encode()
    return (payload+b'.'+signature).decode()


def decode_state(token, secret):
    if not token:
        return {}
    payload, sep, signature = token.encode().partition(b'.')
    if not sep or not hmac.compare_digest(hmac.digest(secret,payload,'sha256').hex().encode(),signature):
        raise ValueError('Invalid conversation state')
    decoded = json.loads(base64.urlsafe_b64decode(payload))
    if decoded['expires'] < time.time():
        return {}
    state = decoded['state']
    for item in state.get('listings',[]):
        if item.get('price') is not None:
            item['price'] = Decimal(item['price'])
    return state


def answer(body):
    if not isinstance(body,dict):
        raise ValueError('Invalid message')
    message, upload, token = (body.get(field,'') for field in ('message','photo','token'))
    if not all(isinstance(value,str) for value in (message,upload,token)):
        raise ValueError('Invalid message')
    if len(message)>1000 or len(upload)>900_000 or len(token)>32_000 or not (message.strip() or upload):
        raise ValueError('Invalid message length')
    secret = session_secret()
    state = decode_state(token,secret)
    profile = body.get('profile')
    age = str(profile.get('age','')) if isinstance(profile,dict) else ''
    age = age if age.isascii() and age.isdigit() and 13 <= int(age) <= 99 else ''
    photo = prepare_photo(base64.b64decode(upload,validate=True)) if upload else None
    key = os.getenv('GEMINI_API_KEY','').strip()
    reply = shopping_reply(message,photo,state,{'age':age},products(),guidance_index,key,body.get('review') is True)
    return {'text':reply['text'],'sources':reply.get('sources',[]),'token':encode_state(state,secret)}


class handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_POST(self):
        try:
            length = int(self.headers.get('Content-Length','0'))
            if not 0 < length <= 1_000_000:
                raise ValueError('Invalid request size')
            result = answer(json.loads(self.rfile.read(length)))
            status = 200
        except (ValueError, OSError, Image.DecompressionBombError):
            status, result = 400, {'error':'The message or image could not be opened.'}
        except (requests.RequestException,RuntimeError,IndexError,KeyError):
            status, result = 503, {'error':'Serein’s answer service is temporarily unavailable.'}
        data = json.dumps(result,ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)
