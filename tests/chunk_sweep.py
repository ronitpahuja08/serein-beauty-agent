"""Chunk size / overlap / top-k sweep for the guidance passages (needs Ollama + the app's embed model).

For each guidance chunk size (sentence-packed, characters) and sentence overlap, rebuilds the document
set, embeds it with the app's embedding model, and scores the hand-written retrieval set from
evaluate_retrieval.py at the app's threshold/boost/lexical settings for several k.
Product records keep the app's 700/100 character chunking so only the guidance setting varies.
Writes data/chunk_sweep.json. Developer-authored queries; not an independent benchmark.
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'tests'))
import backend, catalog  # noqa: E402
from evaluate_retrieval import SUPPORTED, UNSUPPORTED, matches  # noqa: E402

SIZES = [300, 500, 700, 1000]
OVERLAPS = [0, 1, 2]
KS = [3, 6, 10]
APP = (700, 1, 6)
_cache = {}


def embed_docs(docs):
    texts = ['search_document: ' + d['title'] + ' ' + d.get('topic', '') + ' ' + d['text'] for d in docs]
    todo = [t for t in dict.fromkeys(texts) if t not in _cache]
    for i in range(0, len(todo), 20):
        for t, v in zip(todo[i:i + 20], backend.embeddings(todo[i:i + 20])): _cache[t] = v
    v = np.array([_cache[t] for t in texts], dtype=np.float32)
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-10)


def score(docs, vectors, qv, products, k):
    hits, rr = 0, 0.0
    for q, exp in SUPPORTED:
        prefer = 'product' if catalog.detect_brand(q, products) else 'guidance'
        res = backend.rank(qv[q], q, docs, vectors, k, .65, prefer, .03, True)
        pos = next((i for i, d in enumerate(res, 1) if matches(d, exp)), None)
        hits += pos is not None; rr += 1 / pos if pos else 0
    rejected = sum(not backend.rank(qv[q], q, docs, vectors, k, .65, None, .03, True) for q in UNSUPPORTED)
    return hits, round(rr / len(SUPPORTED), 3), rejected


def main():
    products = catalog.enrich(backend.read_data('products.json'))
    qv = {q: backend.query_vector(q) for q, _ in SUPPORTED}; qv.update({q: backend.query_vector(q) for q in UNSUPPORTED})
    rows = []
    for size in SIZES:
        for ov in OVERLAPS:
            docs = backend.make_documents(size, ov); vectors = embed_docs(docs)
            backend._DF_CACHE.clear()
            g = [len(d['text']) for d in docs if d['kind'] == 'guidance']
            for k in KS:
                hits, mrr, rej = score(docs, vectors, qv, products, k)
                rows.append({'guide_chunk_chars': size, 'overlap_sentences': ov, 'k': k, 'guidance_chunks': len(g),
                             'mean_guidance_chunk_chars': round(float(np.mean(g))), 'hit_at_k': f'{hits}/{len(SUPPORTED)}',
                             'mrr': mrr, 'unrelated_rejected': f'{rej}/{len(UNSUPPORTED)}', 'app_setting': (size, ov, k) == APP})
                print(rows[-1], flush=True)
    out = {'note': __doc__.strip(), 'embed_model': backend.EMBED_MODEL, 'threshold': .65, 'guidance_boost': .03,
           'lexical_rescue': True, 'n_supported': len(SUPPORTED), 'n_unrelated': len(UNSUPPORTED), 'rows': rows}
    (ROOT / 'data' / 'chunk_sweep.json').write_text(json.dumps(out, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
