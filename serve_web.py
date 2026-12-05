"""Serve the production frontend and API on localhost for rehearsal."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import secrets

from api.chat import handler

os.environ.setdefault('SEREIN_SESSION_SECRET',secrets.token_urlsafe(32))


class LocalHandler(handler,SimpleHTTPRequestHandler):
    pass


if __name__ == '__main__':
    root = Path(__file__).with_name('public')
    with ThreadingHTTPServer(('127.0.0.1',8502),partial(LocalHandler,directory=str(root))) as server:
        print('Serein web preview: http://127.0.0.1:8502/',flush=True)
        server.serve_forever()
