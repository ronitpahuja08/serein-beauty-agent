"""Per-turn deadlines and aggregate counters only. Never log queries, images or keys."""
import time
from contextvars import ContextVar, copy_context
from collections import Counter
from threading import Lock
from urllib.parse import urlsplit
import requests

_active = ContextVar('active_turn', default=None)


class Turn:
    def __init__(self, seconds=35):
        self.start = time.monotonic()
        self.end = self.start + seconds
        self.counts = Counter()
        self.guidance_fallbacks = Counter()
        self.lock = Lock()

    def __enter__(self):
        self.context = _active.set(self)
        return self

    def __exit__(self, *exc):
        _active.reset(self.context)

    def report(self):
        result = {'ms':round((time.monotonic()-self.start)*1000), 'requests':dict(self.counts)}
        if self.guidance_fallbacks:
            result['guidance_fallbacks'] = dict(self.guidance_fallbacks)
        return result


def guidance_fallback(reason):
    turn = _active.get()
    if turn:
        with turn.lock:
            turn.guidance_fallbacks[reason] += 1


def submit(pool, function, *args, **kwargs):
    return pool.submit(copy_context().run, function, *args, **kwargs)


def call(method, url, **kwargs):
    turn = _active.get()
    if turn:
        left = turn.end - time.monotonic()
        if left <= 0:
            raise requests.Timeout('Turn deadline reached')
        host = urlsplit(url).hostname
        provider_limit = 25 if host in ('127.0.0.1','localhost','::1') else 14 if host in ('generativelanguage.googleapis.com','api.openai.com') else 6
        kwargs['timeout'] = min(kwargs.get('timeout',8), left, provider_limit)
        with turn.lock:
            turn.counts[urlsplit(url).hostname] += 1
    response = method(url, **kwargs)
    # One bounded retry for transient Gemini responses, never for authentication failures.
    if urlsplit(url).hostname == 'generativelanguage.googleapis.com' and getattr(response,'status_code',0) in (429,500,502,503,504):
        try:
            delay = min(max(float(getattr(response,'headers',{}).get('Retry-After','.25')),0),1)
        except (TypeError,ValueError):
            delay = .25
        left = turn.end - time.monotonic() if turn else 30
        if left > delay + .5:
            time.sleep(delay)
            kwargs['timeout'] = min(kwargs.get('timeout',14),14,(turn.end-time.monotonic()) if turn else 14)
            if turn:
                with turn.lock:
                    turn.counts[urlsplit(url).hostname] += 1
            response = method(url, **kwargs)
    return response


def repair_budget_available():
    """Reserve time for a single optional repair; never extend the turn deadline."""
    turn = _active.get()
    return turn is None or turn.end-time.monotonic() >= 8
