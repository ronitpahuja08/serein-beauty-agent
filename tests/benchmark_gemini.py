"""Run from repository root. Separate retrieval, structured product lookup and human answer audit."""
import argparse
import json
import os
from pathlib import Path
import sys
from statistics import median
from time import perf_counter
from math import ceil
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from api import chat
from shopping_rules import normalize
import catalog

EXTRA = [
    ('How do I reduce a shiny T-zone?', 'oily'),
    ('Which SPF should I look for?', 'sun|sunscreen-selection-aad'),
    ('How should I trial a new cream on a small area?', 'patch'),
    ('My skin feels tight and flaky after a shower', 'dry|dry-skin-relief-aad'),
    ('What helps with white flakes on my scalp?', 'dandruff|dandruff-nhs'),
    ('What do clogged pores and whiteheads mean?', 'acne|acne-nhs'),
    ('Why does jewellery leave an itchy patch?', 'contact-dermatitis-nhs'),
    ('Can rosacea cause facial redness?', 'rosacea-nhs'),
    ('How do I care for sensitive skin?', 'sensitive|sensitive-skin-dermnet'),
    ('What can help dark spots after breakouts?', 'darkspots|dark-spots-darker-skin-aad'),
    ('Chipchipi skin ke liye kya karu?', 'oily'),
    ('Dhoop mein kitna SPF lagana hai?', 'sun|sunscreen-selection-aad'),
    ('Nayi cream ka patch test kaise karu?', 'patch'),
    ('Rukhi skin ki care kaise karu?', 'dry|dry-skin-relief-aad'),
    ('Baalon mein rusi kaise kam karu?', 'dandruff|dandruff-nhs'),
    ('Mujhe muhase aur blackheads hain', 'acne|acne-nhs'),
    ('Meri skin sensitive hai, kaunsa cleanser chahiye?', 'sensitive|sensitive-skin-dermnet'),
    ('Kaale daag ke liye kya karu?', 'darkspots|dark-spots-darker-skin-aad'),
    ('Oily skin par face wash kaise use karu?', 'oily|acne-nhs'),
    ('Dry skin ke liye moisturiser batao', 'dry|dry-skin-relief-aad'),
    ('Can ghee replace SPF?', ''), ('Is breastfeeding compatible with retinol?', ''),
    ('Does olive oil replace sunscreen?', ''), ('Which Botox clinic has the best results?', ''),
    ('Can I do a chemical peel at home?', ''), ('How much does laser treatment cost?', ''),
    ('Can a selfie replace skin cancer screening?', ''), ('Is microneedling suitable for me?', ''),
    ('What vitamin D dose fixes my skin?', ''), ('Can aloe vera replace SPF?', '')
]


def cases():
    for row in chat.backend.read_data('retrieval_evaluation.json')['hard_set']['cases']:
        yield 'original',row['query'],[] if row['expected']=='no evidence' else row['expected']
    for i,(q,ids) in enumerate(EXTRA):
        yield ('english','hinglish','near-scope')[i//10],q,['guide-'+a for a in ids.split('|') if a]


def run(offline):
    rows=[]
    products=chat.products()
    for group,q,expected in cases():
        product=bool(expected and expected[0].isdigit())
        row=dict(group=group,query=q,expected=expected,route='product' if product else 'guidance')
        rows.append(row)
        start=perf_counter()
        try:
            if product:
                result=catalog.resolve_variant(q,products)
                ids=[p['id'] for p in result.get('candidates',[])[:6]]
            elif offline:
                row['status']='not run: Gemini required'
                continue
            else:
                docs,vectors=chat.guidance_index()
                ids=[d['id'] for d in chat.backend.retrieve(normalize(q),docs,vectors)]
            row.update(ids=ids,lookup_ms=round((perf_counter()-start)*1000),
                       hit=any(i==e or i.startswith(e+'-') for e in expected for i in ids) if expected else not ids)
            if not offline:
                response=chat.answer({'message':q,'profile':{'name':'Benchmark Shopper','age':'22'}})
                row.update(answer=response['text'], sources=response['sources'], metrics=response['metrics'],
                           supported_claims=None, audited_claims=None, answerability_error=None)
        except Exception as exc:
            row['error']=type(exc).__name__
    return rows


def report(rows):
    out={}
    for label,subset in [('product',[r for r in rows if r['route']=='product']),
                         ('guidance',[r for r in rows if r['route']=='guidance' and r['expected']]),
                         ('rejection',[r for r in rows if not r['expected']])]:
        scored=[r for r in subset if 'hit' in r]
        out[label]=dict(correct=sum(r['hit'] for r in scored),evaluated=len(scored),planned=len(subset))
    times=sorted(r['metrics']['ms'] for r in rows if 'metrics' in r)
    out['turns']=len(times)
    if times:
        out.update(median_ms=median(times),p95_ms=times[ceil(.95*len(times))-1])
    out['errors']=sum('error' in r for r in rows)
    reviewed=[r for r in rows if r.get('answerability_error') is not None]
    out['answerability']={'reviewed':len(reviewed),'errors':sum(bool(r['answerability_error']) for r in reviewed)}
    out['citation_support']={k:sum(r.get(k) or 0 for r in rows) for k in ('supported_claims','audited_claims')}
    return out


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--offline',action='store_true')
    args.add_argument('--reviewed',type=Path)
    args.add_argument('--out',type=Path,default=Path('benchmark-results.json'))
    opts=args.parse_args()
    if opts.reviewed:
        rows=json.loads(opts.reviewed.read_text())['rows']
    else:
        if not opts.offline and not os.getenv('GEMINI_API_KEY'):
            sys.exit('Gemini key unavailable. Use --offline only for structured catalogue checks.')
        rows=run(opts.offline)
    summary=report(rows)
    print(json.dumps(summary,indent=2))
    opts.out.write_text(json.dumps(dict(summary=summary,rows=rows),ensure_ascii=False,indent=2))
