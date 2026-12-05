import numpy as np, json, pathlib, collections, hashlib, pyarrow.parquet as pq, joblib
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,balanced_accuracy_score,confusion_matrix,classification_report
p=pathlib.Path('work/image_research'); d=np.load(p/'acne_features.npz'); X=d['X'];y=d['y'];s=d['split']; tr=s=='train';te=s=='test'; model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500,C=.01,random_state=42));model.fit(X[tr],y[tr]); pred=model.predict(X[te]); labels=[int(z) for z in sorted(set(y))]; majority=int(collections.Counter(y[tr]).most_common(1)[0][0]); hashes=collections.defaultdict(set)
for f in sorted(p.glob('acne04-shard*.parquet')):
 for b in pq.ParquetFile(f).iter_batches(columns=['split','image'],batch_size=30):
  for row in b.to_pylist(): hashes[hashlib.sha256(row['image']['bytes']).hexdigest()].add(row['split'])
r={'n':len(y),'train_n':int(tr.sum()),'test_n':int(te.sum()),'train_distribution':dict(collections.Counter(map(int,y[tr]))),'test_distribution':dict(collections.Counter(map(int,y[te]))),'exact_image_duplicates_cross_split':sum(len(v)>1 for v in hashes.values()),'accuracy':float(accuracy_score(y[te],pred)),'balanced_accuracy':float(balanced_accuracy_score(y[te],pred)),'majority_class':majority,'majority_accuracy':float(np.mean(y[te]==majority)),'confusion_labels':labels,'confusion_matrix':confusion_matrix(y[te],pred,labels=labels).tolist(),'classification_report':classification_report(y[te],pred,labels=labels,output_dict=True,zero_division=0)}
(p/'results.json').write_text(json.dumps(r,indent=2),encoding='utf8');joblib.dump(model,p/'experimental_classifier.joblib');print(json.dumps(r,indent=2))
