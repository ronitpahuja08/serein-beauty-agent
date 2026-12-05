"""Retrieval smoke evaluation with a small settings comparison.

For each query the expected source (guide id prefix or product id) was written by hand.
Reports hit@6, MRR and the rejection rate of unrelated queries for several relevance
thresholds and with/without the small guidance-preference boost. Developer-authored;
not an independent benchmark.
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import backend, catalog  # noqa: E402

SUPPORTED = [
    ('What is salicylic acid used for?', ['guide-acne']), ('I have blackheads. What can I do?', ['guide-acne']),
    ('How can I care for dry skin?', ['guide-dry']), ('How do I manage oily skin?', ['guide-oily']),
    ('How do I choose a sunscreen?', ['guide-sun']), ('What does the AAD say about eczema?', ['guide-eczema', 'guide-atopic-eczema']),
    ('What is dandruff care?', ['guide-dandruff']), ('Why do dark spots occur?', ['guide-darkspots', 'guide-dark-spots']),
    ('How can I test a new skin product?', ['guide-patch', 'guide-sensitive-skin-dermnet']),
    ('What triggers rosacea flare ups?', ['guide-rosacea']), ('What causes contact dermatitis from cosmetics?', ['guide-contact-dermatitis']),
    ('How often should I wash my face?', ['guide-skin-care-secrets', 'guide-acne-nhs', 'guide-oily']),
    ('Is benzoyl peroxide good for acne?', ['guide-acne-nhs', 'guide-acne-treatment']),
    ('What is adapalene?', ['guide-acne-treatment', 'guide-acne-nhs']),
    ('My skin stings when I use products', ['guide-sensitive']),
    ('Does SPF need to be water resistant?', ['guide-sun']),
    ('Find CeraVe foaming cleanser 236ml', ['3337875597197']), ('Tell me about CeraVe hydrating cleanser 236 ml', ['3337875597180']),
    ('Tell me about CeraVe blemish control cleanser', ['3337875784054']), ('Which ingredients are in CeraVe moisturising lotion?', ['name:cerave moistur lotion']),
    ('The Derma Co Sali-cinamide anti-acne serum ingredients', ['8904417306521']),
]
UNSUPPORTED = ['Who won the football world cup?', 'How do I repair a bicycle tire?', 'What is the capital of Argentina?',
               'Explain quantum computing.', 'Who wrote Hamlet?', 'Best recipe for butter chicken', 'How do I file income tax returns?']
SETTINGS = [(t, b, lx) for t in (0.60, 0.65, 0.70) for b in (0.0, 0.03) for lx in (False, True)]


def matches(doc, expected):
    for e in expected:
        if e.startswith('name:'):  # any size variant whose title contains all the words
            if doc['kind'] == 'product' and all(w in doc['title'].lower() for w in e[5:].split()):
                return True
        elif doc['id'].startswith(e) or doc.get('product_id') == e:
            return True
    return False


def rank_docs(qv, q, docs, vectors, threshold, boost, prefer, lexical, k=6):
    return backend.rank(qv, q, docs, vectors, k, threshold, prefer, boost, lexical)


def main():
    docs, vectors = backend.build_index()
    products = catalog.enrich(backend.read_data('products.json'))
    def qvec(q):
        return backend.query_vector(q)
    qs = {q: qvec(q) for q, _ in SUPPORTED}; qs.update({q: qvec(q) for q in UNSUPPORTED})
    comparison = []
    for thr, boost, lx in SETTINGS:
        hits, rr = 0, 0.0
        for q, exp in SUPPORTED:
            prefer = 'product' if catalog.detect_brand(q, products) else 'guidance'
            res = rank_docs(qs[q], q, docs, vectors, thr, boost, prefer, lx)
            pos = next((i for i, d in enumerate(res, 1) if matches(d, exp)), None)
            hits += pos is not None; rr += 1 / pos if pos else 0
        rejected = sum(not rank_docs(qs[q], q, docs, vectors, thr, boost, None, lx) for q in UNSUPPORTED)
        comparison.append({'threshold': thr, 'guidance_boost': boost, 'lexical_rescue': lx, 'hit_at_6': f'{hits}/{len(SUPPORTED)}',
                           'mrr': round(rr / len(SUPPORTED), 3), 'unrelated_rejected': f'{rejected}/{len(UNSUPPORTED)}'})
        print(comparison[-1], flush=True)
    # detailed rows for the configuration the app uses
    rows = []
    for q, exp in SUPPORTED:
        prefer = 'product' if catalog.detect_brand(q, products) else 'guidance'
        res = rank_docs(qs[q], q, docs, vectors, 0.65, 0.03, prefer, True)
        pos = next((i for i, d in enumerate(res, 1) if matches(d, exp)), None)
        rows.append({'query': q, 'expected': exp, 'pass': pos is not None, 'rank': pos, 'top_titles': [d['title'] for d in res[:3]]})
    for q in UNSUPPORTED:
        res = rank_docs(qs[q], q, docs, vectors, 0.65, 0.03, None, True)
        rows.append({'query': q, 'expected': 'no evidence', 'pass': not res, 'rank': None, 'top_titles': [d['title'] for d in res[:3]]})
    out = {'note': 'Retrieval smoke test on the local corpus (expected sources written by hand). Not an independent clinical or recommendation evaluation.',
           'app_setting': {'threshold': 0.65, 'guidance_boost': 0.03, 'lexical_rescue': 'rare exact term, floor 0.57', 'k': 6, 'chunking': 'sentence-packed 700 chars, 1-sentence overlap (guidance); 700/100 chars (products)',
                           'embed_model': backend.EMBED_MODEL, 'documents': len(docs)},
           'settings_comparison': comparison, 'total': len(rows), 'pass': sum(r['pass'] for r in rows), 'cases': rows}
    (ROOT / 'data' / 'retrieval_evaluation.json').write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding='utf8')
    for r in rows:
        print('PASS' if r['pass'] else 'FAIL', r['query'], r['rank'], r['top_titles'][:2])
    print('TOTAL', out['pass'], '/', out['total'])


if __name__ == '__main__':
    main()
