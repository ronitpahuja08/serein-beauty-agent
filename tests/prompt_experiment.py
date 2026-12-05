"""Prompt experiment for the local answer model (Qwen 2.5 3B on CPU).

Compares prompt variants on the same retrieved evidence and records: whether the raw model
output had valid citation markers, whether the final answer needed the excerpt fallback,
the share of sentences with lexical support in a cited source, and latency.
Writes data/prompt_experiment.json. Developer-run; small sample; not a benchmark.
"""
import json, re, sys, time
from pathlib import Path
import requests
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import backend, catalog, assistant  # noqa: E402

QUERIES = ['What does salicylic acid do?', 'How do I choose a sunscreen?', 'What triggers rosacea?', 'How should I wash my face?',
           'What helps fade dark spots?', 'Is retinol bad for very dry skin?', 'What helps dandruff?', 'How should I care for oily skin?',
           'What is adapalene?', 'How do I look after eczema?']

SYSTEM_B = backend.SYSTEM_COMPACT



def call(system, user):
    t = time.time()
    r = requests.post(backend.OLLAMA + '/api/chat', json={'model': backend.CHAT_MODEL, 'stream': False, 'keep_alive': '30m',
                      'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
                      'options': {'temperature': 0.1, 'num_predict': 220, 'num_ctx': 3072, 'num_gpu': 0}}, timeout=180)
    r.raise_for_status()
    return r.json()['message']['content'].strip(), round(time.time() - t, 1)


def main():
    docs, vectors = backend.build_index()
    products = catalog.enrich(backend.read_data('products.json'))
    ctx = {'docs': docs, 'vectors': vectors, 'products': products}
    rows = []
    for q in QUERIES:
        concerns = assistant.detect_concerns(q)
        evidence = assistant.discovery_evidence(concerns, docs) if concerns else backend.retrieve(q, docs, vectors, prefer='guidance')
        evidence = evidence[:4]
        if not evidence:
            rows.append({'query': q, 'note': 'no evidence retrieved'}); continue
        for variant in ('A_current', 'B_format_example', 'B_plus_support_check'):
            if variant == 'A_current':
                system, user = backend.build_prompt(q, evidence, None, style='legacy')
            else:
                system, user = SYSTEM_B, backend.build_prompt(q, evidence, None, style='compact')[1]
            raw, secs = call(system, user)
            marks = [int(x) for x in re.findall(r'\[(\d+)\]', raw)]
            valid_raw = bool(marks) and all(1 <= m <= len(evidence) for m in marks)
            if variant == 'B_plus_support_check':
                final, info = backend.support_check(raw, evidence)
                fallback = final is None
            else:
                fallback, info = not valid_raw, backend.support_check(raw, evidence)[1]
            rows.append({'query': q, 'variant': variant, 'valid_citations_raw': valid_raw, 'fallback_needed': fallback,
                         'sentences': info['sentences'], 'supported_sentences': info['supported'], 'seconds': secs, 'raw': raw[:700]})
            print(variant, q[:40], 'valid' if valid_raw else 'INVALID', 'fallback' if fallback else 'ok',
                  f"{info['supported']}/{info['sentences']} supported", f'{secs}s', flush=True)
    summary = {}
    for v in ('A_current', 'B_format_example', 'B_plus_support_check'):
        vr = [r for r in rows if r.get('variant') == v]
        summary[v] = {'answers': len(vr), 'valid_citations_raw': sum(r['valid_citations_raw'] for r in vr),
                      'fallback_needed': sum(r['fallback_needed'] for r in vr),
                      'supported_sentences': f"{sum(r['supported_sentences'] for r in vr)}/{sum(r['sentences'] for r in vr)}",
                      'median_seconds': sorted(r['seconds'] for r in vr)[len(vr) // 2] if vr else None}
    out = {'note': 'Small developer-run prompt comparison on one CPU while another job was running; latency is indicative only. '
                   '"Supported" means at least 60% of the sentence content words occur in one source passage (lexical check, not fact-checking).',
           'model': backend.CHAT_MODEL, 'summary': summary, 'rows': rows}
    (ROOT / 'data' / 'prompt_experiment.json').write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding='utf8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
