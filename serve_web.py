"""Serve the production frontend and API on localhost for rehearsal."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import secrets

# Keep local signed context valid when the rehearsal server restarts.
os.environ['SEREIN_LOCAL_MODE'] = '1'
if not os.getenv('SEREIN_SESSION_SECRET'):
    runtime = Path(__file__).with_name('.serein')
    runtime.mkdir(mode=0o700, exist_ok=True)
    secret_file = runtime / 'session-secret'
    if not secret_file.exists():
        with secret_file.open('x') as output:
            output.write(secrets.token_urlsafe(32))
        secret_file.chmod(0o600)
    os.environ['SEREIN_SESSION_SECRET'] = secret_file.read_text().strip()

from api.chat import handler


class LocalHandler(handler,SimpleHTTPRequestHandler):
    pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1', help='Use 0.0.0.0 only for a trusted Wi-Fi iPhone rehearsal.')
    args = parser.parse_args()
    root = Path(__file__).with_name('public')
    with ThreadingHTTPServer((args.host,8502),partial(LocalHandler,directory=str(root))) as server:
        print('Serein web preview: http://127.0.0.1:8502/',flush=True)
        server.serve_forever()
