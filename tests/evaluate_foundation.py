"""Compare the frozen baseline against current guidance retrieval; no generation score.
Run with EMBED_PROVIDER=ollama. The frozen cases are developer-authored, not independent.
"""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import backend
from shopping_rules import normalize
from evaluate_retrieval import matches

def main():
    cases=json.loads((ROOT/'evaluation/query-set.json').read_text())
    baseline=json.loads((ROOT/'evaluation/rag-baseline.json').read_text())
    docs=backend.make_documents(include_products=False)
    vectors=np.load(ROOT/'evaluation/guidance-vectors.npz')['vectors']
    results=[]
    for row in cases:
        q=normalize(row['query'])
        # Raw rank remains distinct from the unsupported-policy gate.
        raw=backend.rank(backend.query_vector(q),q,docs,vectors,k=6,prefer='guidance')
        found=backend.retrieve(row['query'],docs,vectors,k=6,prefer='guidance')
        position=next((i for i,d in enumerate(found,1) if matches(d,row['expected'])),None)
        results.append({**row,'normalized_query':q,'rank':position,
                       'raw_retrieved':[d['id'] for d in raw], 'retrieved':[d['id'] for d in found],
                       'pass':position is not None if row['expected'] else not found})
    summaries={}
    for group in ('development','fresh','unsupported'):
        before=[r for r in baseline['cases'] if r['split']==group]
        after=[r for r in results if r['split']==group]
        summaries[group]={'baseline_passed':sum(r['raw_retrieval_pass'] for r in before),
            'current_passed':sum(r['pass'] for r in after),'total':len(after)}
        print(group,summaries[group],flush=True)
    report={'provider':backend.EMBED_PROVIDER,'model':backend.EMBED_MODEL,'chunks':len(docs),
            'scope':'guidance retrieval only; no generated answer factual accuracy measured',
            'limitations':'Developer-authored regression comparison, not independent validation or clinical accuracy. Unsupported improvement includes an explicit policy filter, not a better embedding score. Different corpus/provider from the historical 17/20 result.',
            'summaries':summaries,'cases':results}
    (ROOT/'evaluation/rag-current.json').write_text(json.dumps(report,indent=2))
    for r in results:
        if not r['pass']:print('FAIL',r['query'],r['retrieved'])

if __name__=='__main__':main()
