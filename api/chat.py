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
import re

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / '.env')

# The deployed web chat uses hosted embeddings exclusively.
if os.getenv('SEREIN_LOCAL_MODE') != '1':
    os.environ['EMBED_PROVIDER'] = 'openai' if __import__('openai_provider').enabled() else 'gemini'
import numpy as np
from PIL import Image
import requests
import backend
from profiles import validate_profile, ProfileError
from turn_metrics import Turn
import catalog
from chat_flow import prepare_photo, shopping_reply


@lru_cache(maxsize=1)
def products():
    return catalog.enrich(backend.read_data('products.json'))


@lru_cache(maxsize=1)
def guidance_index():
    if os.getenv('SEREIN_LOCAL_MODE') == '1' and backend.EMBED_PROVIDER == 'ollama':
        return backend.build_index(include_products=False)
    if not (os.getenv('OPENAI_API_KEY','').strip() if backend.EMBED_PROVIDER == 'openai' else os.getenv('GEMINI_API_KEY','').strip()):
        raise RuntimeError('Configure the selected provider key for hosted retrieval')
    docs = backend.make_documents(include_products=False)
    vectors = np.concatenate([
        backend.embeddings(['search_document: '+d['title']+' '+d['text'] for d in docs[i:i+20]])
        for i in range(0,len(docs),20)])
    return docs, vectors / np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-10)


def session_secret():
    # A dedicated random key is recommended. Gemini deployments can derive one
    # from their server-only API key if a separate secret has not been set.
    secret = os.getenv('SEREIN_SESSION_SECRET') or os.getenv('GEMINI_API_KEY') or os.getenv('OPENAI_API_KEY')
    if not secret:
        raise RuntimeError('Configure a session secret or the selected provider key')
    return hashlib.sha256(('serein-state-v1:'+secret).encode()).digest()


def encode_state(state, secret):
    payload = base64.urlsafe_b64encode(json.dumps(
        {'expires':int(time.time())+30*24*60*60,'state':state},default=str,separators=(',',':')).encode())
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
        return {'_expired':True}
    state = decoded.get('state')
    if not isinstance(state,dict) or not isinstance(state.get('listings',[]),list):
        raise ValueError('Invalid conversation state')
    for item in state.get('listings',[]):
        if not isinstance(item,dict):
            raise ValueError('Invalid conversation listings')
        if item.get('price') is not None:
            item['price'] = Decimal(item['price'])
    return state


def answer(body):
    with Turn() as turn:
        result = _answer(body)
        result['metrics'] = turn.report()
        return result


def _answer(body):
    if not isinstance(body,dict):
        raise ValueError('Invalid message')
    message, upload, token = (body.get(field,'') for field in ('message','photo','token'))
    if not all(isinstance(value,str) for value in (message,upload,token)):
        raise ValueError('Invalid message')
    if len(message)>1000 or len(upload)>900_000 or len(token)>32_000 or not (message.strip() or upload):
        raise ValueError('Invalid message length')
    secret = session_secret()
    state = decode_state(token,secret)
    if state.pop('_expired',False):
        return {'text':'Your previous chat expired. Please repeat your product, preferences and budget.', 'sources':[], 'token':''}
    profile = validate_profile(body.get('profile', state.get('_profile')))
    if upload and body.get('review') is not True:
        raise ValueError('Photo processing requires consent')
    photo = prepare_photo(base64.b64decode(upload,validate=True)) if upload else None
    key = os.getenv('OPENAI_API_KEY' if backend.openai_provider.enabled() else 'GEMINI_API_KEY','').strip()
    mode = body.get('mode','chat')
    if mode not in ('chat','transcribe','ingredient'):
        raise ValueError('Unknown mode')
    if mode != 'chat':
        result = {'sources':[], 'token':token}
        if mode == 'transcribe':
            if not photo or body.get('review') is not True:
                raise ValueError('Transcription requires consent')
            if not key:
                result.update(transcription='', ocr_status='unavailable',
                              text='Photo transcription is unavailable. Paste the ingredients to continue.')
                return result
            try:
                label = backend.extract_label_with_gemini(photo,'image/jpeg',key).strip()
                # An explicit marker preserves the readable part of a partial label.
                visible = re.sub(r'(?i)\[unreadable\]', '', label).strip(',. \n\t')
                if not 3 <= len(label) <= 12000 or not visible or re.search(
                    r'(?i)^(?:unreadable|not legible|no (?:visible |legible )?(?:list|ingredients?)|(?:i )?(?:cannot|can.t) read)\b',
                    visible
                ):
                    label = ''
            except (requests.RequestException,RuntimeError,ValueError,IndexError,KeyError,AttributeError,TypeError):
                result.update(transcription='', ocr_status='unavailable',
                              text='Photo transcription is temporarily unavailable. You can paste the ingredients and keep chatting.')
                return result
            partial = bool(re.search(r'(?i)\[unreadable\]', label))
            if partial:
                text = 'Some text was unclear. Correct each [unreadable] section before confirming, or retake the photo.'
            elif label:
                text = 'Review the transcription against the package and confirm it.'
            else:
                text = 'I couldn’t transcribe this label. Try a clearer photo or paste the ingredients.'
            result.update(transcription=label, text=text, ocr_status='partial' if partial else 'ready' if label else 'unreadable')
        else:
            label = body.get('ingredients')
            if (upload or not isinstance(label,str) or not label.strip() or len(label)>12000 or
                    re.search(r'(?i)\[unreadable\]',label)):
                raise ValueError('Confirm a valid label first')
            term = re.sub(r'(?i)^(?:does (?:it|this|the label|this product) (?:have|contain|include)|is there|check for|is)\s+', '', message.strip())
            term = re.sub(r'(?i)\s+(?:present|listed|in (?:it|this|the list|the label))$', '', term.rstrip('?.! '))
            if not re.fullmatch(r"[\w ()/.'+-]{1,100}", term) or len(term.split())>7:
                result['text']='Enter one ingredient name to check the confirmed label.'
            else:
                result['text']='Confirmed label · '+backend.ingredient_check(label,term)
        return result
    if body.get('localPhoto') is True and not photo:
        state.setdefault('interview',{})
    history = state.get('_history', [])[-8:]
    reply = shopping_reply(message,photo,state,profile,products(),guidance_index,key,body.get('review') is True)
    state['_history'] = (history + [{'role':'user','content':message[:500]},
        {'role':'assistant','content':reply['text'][:500]}])[-8:]
    state['_profile'] = profile
    cards = [{'title':item.get('title','Product'), 'store':item.get('store',''),
              'image_url':item.get('image_url'), 'number':i}
             for i,item in enumerate(state.get('listings',[]),1)] if 'retailer_query' in state else []
    return {'text':reply['text'],'sources':reply.get('sources',[]),'products':cards,'token':encode_state(state,secret)}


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
        except ProfileError as exc:
            status, result = 400, {'error':str(exc)}
        except (ValueError, OSError, Image.DecompressionBombError):
            status, result = 400, {'error':'The message or image could not be opened.'}
        except (requests.RequestException,RuntimeError,IndexError,KeyError,TypeError,AttributeError):
            status, result = 503, {'error':'Serein’s answer service is temporarily unavailable.'}
        data = json.dumps(result,ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)
