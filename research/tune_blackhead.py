import numpy as np, pathlib, json, joblib
from sklearn.model_selection import StratifiedKFold,train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score,f1_score,classification_report,confusion_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
p=pathlib.Path('work/image_research');m=np.load(p/'blackhead_features.npz');r=np.load(p/'resnet_blackhead_features.npz');assert np.array_equal(m['files'],r['files']); y=m['y'];features={'mobile':m['X'],'resnet':r['X'],'combined':np.concatenate([m['X'],r['X']],axis=1)}
tr,te=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y);cv=StratifiedKFold(n_splits=3,shuffle=True,random_state=43); rows=[]
configs=[('mobile','lr',.01),('mobile','svm',.1),('resnet','lr',.01),('resnet','svm',.1),('combined','lr',.01),('combined','svm',.1),('combined','rbf',.1),('combined','rbf',1)]
def model(typ,c):
 est=LogisticRegression(max_iter=1000,C=c,class_weight='balanced',random_state=42) if typ=='lr' else SVC(kernel='linear' if typ=='svm' else 'rbf',C=c,class_weight='balanced',random_state=42)
 return make_pipeline(StandardScaler(),est)
for feat,typ,c in configs:
 yv=[];pv=[];X=features[feat]
 for a,b in cv.split(X[tr],y[tr]):
  md=model(typ,c);md.fit(X[tr[a]],y[tr[a]]);yv.extend(y[tr[b]]);pv.extend(md.predict(X[tr[b]]))
 macro=f1_score(yv,pv,average='macro');black=f1_score(yv,pv,labels=['Blackheads'],average='macro'); row={'features':feat,'model':typ,'C':c,'cv_macro_f1':macro,'cv_blackhead_f1':black,'score':(macro+black)/2};rows.append(row);print(row,flush=True)
best=max(rows,key=lambda x:x['score']);X=features[best['features']];md=model(best['model'],best['C']);md.fit(X[tr],y[tr]);pred=md.predict(X[te]);labels=sorted(set(y));out={'note':'Experimental comparison selected using training-only 3-fold CV. Test images are the same held-out images seen in earlier experiments; filename-based groups are proxies, not verified unique patients; no healthy-skin class. Not for diagnosis.','cv_candidates':rows,'selected':best,'test_n':len(te),'test_accuracy':accuracy_score(y[te],pred),'test_report':classification_report(y[te],pred,output_dict=True,zero_division=0),'labels':labels,'test_confusion':confusion_matrix(y[te],pred,labels=labels).tolist()};(p/'blackhead_tuned_results.json').write_text(json.dumps(out,indent=2),encoding='utf8');joblib.dump(md,p/'blackhead_tuned_classifier.joblib');print(json.dumps(out,indent=2),flush=True)
