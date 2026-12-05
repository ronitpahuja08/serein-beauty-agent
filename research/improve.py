import os,collections,hashlib,json,pathlib
import numpy as np, pyarrow.parquet as pq,joblib
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score,balanced_accuracy_score,f1_score,recall_score,confusion_matrix
p=pathlib.Path('work/image_research');d=np.load(p/'acne_features.npz'); X=d['X'];y=d['y'];s=d['split'];h=[]
for f in sorted(p.glob('acne04-shard*.parquet')):
 for b in pq.ParquetFile(f).iter_batches(columns=['image'],batch_size=30):
  for r in b.to_pylist():h.append(hashlib.sha256(r['image']['bytes']).hexdigest())
h=np.array(h);tr=np.flatnonzero(s=='train'); shared=set(h[tr]);te=np.flatnonzero((s=='test') & np.array([v not in shared for v in h])); groups=h[tr];cv=StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=47)
configs=[('baseline',None,.01),('balanced', 'balanced',.01),('severe_x2',{0:1,1:1,2:2,3:1},.01),('severe_x3',{0:1,1:1,2:3,3:1},.01),('severe_x4',{0:1,1:1,2:4,3:1},.01)]
rows=[]
for name,w,C in configs:
 pred=np.empty(len(tr),int)
 for a,b in cv.split(X[tr],y[tr],groups):
  model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=600,C=C,class_weight=w,random_state=42));model.fit(X[tr[a]],y[tr[a]]);pred[b]=model.predict(X[tr[b]])
 rec=recall_score(y[tr],pred,labels=[0,1,2,3],average=None,zero_division=0);mf=f1_score(y[tr],pred,average='macro'); rows.append({'config':name,'weights':w,'cv_macro_f1':float(mf),'cv_severe_recall':float(rec[2]),'cv_accuracy':float(accuracy_score(y[tr],pred)),'cv_objective':float((mf+rec[2])/2)}); print(rows[-1],flush=True)
best=max(rows,key=lambda x:x['cv_objective']); w=next(w for n,w,c in configs if n==best['config']); model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=600,C=.01,class_weight=w,random_state=42));model.fit(X[tr],y[tr]); pred=model.predict(X[te]); out={'selection':'three-fold stratified exact-image-hash groups within training set; objective mean of macro-F1 and severe recall','candidates':rows,'selected':best['config'],'test_n':len(te),'test_accuracy':accuracy_score(y[te],pred),'test_balanced_accuracy':balanced_accuracy_score(y[te],pred),'test_macro_f1':f1_score(y[te],pred,average='macro'),'test_recalls':recall_score(y[te],pred,labels=[0,1,2,3],average=None).tolist(),'test_confusion':confusion_matrix(y[te],pred,labels=[0,1,2,3]).tolist()}; (p/'improved_results.json').write_text(json.dumps(out,indent=2),encoding='utf8');joblib.dump(model,p/'improved_classifier.joblib');print(json.dumps(out,indent=2),flush=True)
