"""Compare semantic-only and conservative reranking on frozen local guidance vectors.
No generation or factual-accuracy score. Requires local nomic-embed-text.
"""
import json,sys
from pathlib import Path
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
import backend
from evaluate_retrieval import matches
from retrieval_rerank import rerank
from shopping_rules import normalize,UNSUPPORTED

rows=json.loads((ROOT/'evaluation/query-set.json').read_text())
docs=backend.make_documents(include_products=False)
vectors=np.load(ROOT/'evaluation/guidance-vectors.npz')['vectors']
assert backend.EMBED_PROVIDER=='ollama' and len(docs)==len(vectors)
results=[]
for row in rows:
 q=normalize(row['query'])
 if UNSUPPORTED.search(q): before=after=[]
 else:
  vector=backend.query_vector(q)
  before=backend.rank(vector,q,docs,vectors,k=6,prefer='guidance')
  after=rerank(q,backend.rank(vector,q,docs,vectors,k=18,prefer='guidance'),6)
 def measure(found):
  rank=next((i for i,d in enumerate(found,1) if matches(d,row['expected'])),None)
  return {'pass':rank is not None if row['expected'] else not found,'rank':rank,
          'source_pages':len({d['url'] for d in found}),'ids':[d['id'] for d in found]}
 results.append({**row,'before':measure(before),'after':measure(after)})
summary={}
for split in ('development','fresh','unsupported'):
 group=[r for r in results if r['split']==split]
 summary[split]={'total':len(group),**{f'{method}_passed':sum(r[method]['pass'] for r in group) for method in ('before','after')}}
print(json.dumps(summary),flush=True)
report={'scope':'Developer-authored local nomic regression; not hosted OpenAI or factual accuracy.', 'summary':summary,'cases':results}
(ROOT/'evaluation/evidence-reranking.json').write_text(json.dumps(report,indent=2))
