"""Keyword reranking and source diversity within semantically eligible evidence.

Uses standard BM25 and reciprocal-rank fusion, implemented for Serein's small
corpus. Keyword scores never admit documents below the existing semantic gate.
"""
from collections import Counter
import math
import re

STOP = set('a an and are as at be by can do does for from how i in is it me my of on or that the this to was what when where which why with you'.split())

def terms(text):
    return [word for word in re.findall(r'[a-z0-9]+',text.lower()) if word not in STOP]

def rerank(query, candidates, limit):
    if not candidates or limit <= 0: return []
    bags = [Counter(terms(d.get('title','')+' '+d['text'])) for d in candidates]
    lengths = [sum(bag.values()) for bag in bags]
    average = sum(lengths)/len(lengths) or 1
    frequencies = Counter(term for bag in bags for term in bag)
    query_terms = set(terms(query))
    scores = []
    for bag,length in zip(bags,lengths):
        score = 0.
        for term in query_terms:
            count = bag[term]
            if count:
                idf = math.log1p((len(bags)-frequencies[term]+.5)/(frequencies[term]+.5))
                score += idf*count*2.5/(count+1.5*(.25+.75*length/average))
        scores.append(score)
    keyword = sorted((i for i,score in enumerate(scores) if score>0),key=lambda i:(-scores[i],i))
    keyword_rank = {index:rank for rank,index in enumerate(keyword,1)}
    order = sorted(range(len(candidates)),key=lambda i:-(1/(61+i)+(1/(60+keyword_rank[i]) if i in keyword_rank else 0)))
    # Retain the strongest semantic result; diversify the rest by source page.
    order = [0]+[i for i in order if i != 0]
    chosen=[]; seen_text=set(); counts=Counter(); deferred=[]
    for i in order:
        row=candidates[i]
        text=' '.join(row['text'].lower().split())
        if text in seen_text: continue
        seen_text.add(text)
        source=row.get('url') or row.get('product_id') or row['id']
        enriched={**row,'matched_by':['semantic']+(['keyword'] if i in keyword_rank else [])}
        if counts[source]>=2:
            deferred.append(enriched); continue
        counts[source]+=1; chosen.append(enriched)
    # A question about one source can still use more than two of its passages.
    return (chosen+deferred)[:limit]
