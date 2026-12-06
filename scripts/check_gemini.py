"""Check server-side Gemini configuration without printing secrets.

Default: configuration only. --live sends one embedding batch and one small generation request.
"""
import argparse
import json
import os
from pathlib import Path
import sys
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
load_dotenv(ROOT/'.env')
parser=argparse.ArgumentParser()
parser.add_argument('--live',action='store_true',help='Use the configured key for two small Gemini API checks.')
args=parser.parse_args()
os.environ['EMBED_PROVIDER']='gemini'
import backend
import requests
from turn_metrics import Turn, call

status={'gemini_key_configured':bool(os.getenv('GEMINI_API_KEY','').strip()),
        'dedicated_session_secret_configured':bool(os.getenv('SEREIN_SESSION_SECRET','').strip()),
        'generation_model':backend.GEMINI_MODEL,'embedding_model':backend.GEMINI_EMBED_MODEL,
        'live_checks':'not requested'}
if args.live:
    if not status['gemini_key_configured']:
        status['live_checks']='not run: GEMINI_API_KEY is missing'
        print(json.dumps(status,indent=2));sys.exit(2)
    try:
        with Turn() as turn:
            vectors=backend.embeddings(['search_document: connection test','search_query: connection test'])
            response=call(requests.post,
                f'https://generativelanguage.googleapis.com/v1beta/models/{backend.GEMINI_MODEL}:generateContent',
                headers={'x-goog-api-key':os.environ['GEMINI_API_KEY']},
                json={'contents':[{'parts':[{'text':'Reply only with the word OK.'}]}],
                      'generationConfig':{'temperature':0,'maxOutputTokens':128}},timeout=14)
            response.raise_for_status()
            text,_=backend._gemini_candidate(response.json())
        status.update(live_checks='passed',embedding_shape=list(vectors.shape),
                      generation_returned_text=bool(text),metrics=turn.report())
    except Exception as exc:
        status.update(live_checks='failed',error_type=type(exc).__name__)
        print(json.dumps(status,indent=2));sys.exit(1)
print(json.dumps(status,indent=2))
