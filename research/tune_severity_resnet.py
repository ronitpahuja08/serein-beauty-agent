import pathlib,json,numpy as np,joblib
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score,f1_score,recall_score,classification_report,confusion_matrix
p=pathlib.Path('work/image_research');m=np.load(p/'acne_features.npz');r=np.load(p/'resnet_acne_features.npz');assert np.array_equal(m['y'],r['y']) and np.array_equal(m['split'],r['split']);y=r['y'];s=r['split'];h=r['hashes'];tr=np.flatnonzero(s=='train');seen=set(h[tr]);te=np.flatnonzero((s=='test') & np.array([x not in seen for x in h]));Xsets={'mobile':m['X'],'resnet':r['X'],'combined':np.concatenate([m['X'],r['X']],axis=1)};cv=StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=47);rows=[]
configs=[('mobile',None),('mobile',{0:1,1:1,2:4,3:1}),('resnet',None),('resnet',{0:1,1:1,2:4,3:1}),('resnet','balanced'),('combined',{0:1,1:1,2:4,3:1}),('combined','balanced')]
for feat,weights in configs:
 X=Xsets[feat];pred=np.zeros(len(tr),int)
 for a,b in cv.split(X[tr],y[tr],h[tr]):
  model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=600,C=.01,class_weight=weights,random_state=42));model.fit(X[tr[a]],y[tr[a]]);pred[b]=model.predict(X[tr[b]])
 macro=f1_score(y[tr],pred,average='macro'); rec=recall_score(y[tr],pred,labels=[0,1,2,3],average=None);row={'features':feat,'weights':weights,'cv_macro_f1':macro,'cv_severe_recall':rec[2],'objective':(macro+rec[2])/2};rows.append(row);print(row,flush=True)
best=max(rows,key=lambda x:x['objective']);weights=best['weights'];X=Xsets[best['features']];md=make_pipeline(StandardScaler(),LogisticRegression(max_iter=600,C=.01,class_weight=weights,random_state=42));md.fit(X[tr],y[tr]);pred=md.predict(X[te]);out={'note':'Exploratory comparison, previously used test set; exact duplicates excluded from test; patient identity unverified. Selection by training-only grouped CV. Research only.','candidates':rows,'selected':best,'test_n':len(te),'accuracy':accuracy_score(y[te],pred),'test_report':classification_report(y[te],pred,labels=[0,1,2,3],output_dict=True,zero_division=0),'confusion':confusion_matrix(y[te],pred,labels=[0,1,2,3]).tolist()};(p/'severity_resnet_tuned.json').write_text(json.dumps(out,indent=2),encoding='utf8');joblib.dump(md,p/'severity_resnet_classifier.joblib');print(json.dumps(out,indent=2),flush=True)
