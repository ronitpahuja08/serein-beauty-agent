import numpy as np,pathlib,json
from sklearn.model_selection import StratifiedKFold
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score,precision_recall_fscore_support,f1_score
p=pathlib.Path('work/image_research');d=np.load(p/'blackhead_features.npz');X=d['X'];y=d['y'];runs=[]
for seed in [17,43,91]:
 pred=np.empty(len(y),dtype=y.dtype);cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=seed)
 for tr,te in cv.split(X,y):
  m=make_pipeline(StandardScaler(),SVC(kernel='linear',C=.1,class_weight='balanced',random_state=42));m.fit(X[tr],y[tr]);pred[te]=m.predict(X[te])
 pre,rec,f1,sup=precision_recall_fscore_support(y,pred,labels=['Blackheads'],average=None,zero_division=0)
 runs.append({'seed':seed,'accuracy':float(accuracy_score(y,pred)),'macro_f1':float(f1_score(y,pred,average='macro')),'blackhead_precision':float(pre[0]),'blackhead_recall':float(rec[0]),'blackhead_f1':float(f1[0]),'blackhead_support':int(sup[0])})
out={'note':'Exploratory repeated five-fold CV over 229 filename-group representatives. Model choice informed by earlier experimentation on this dataset; folds are not independent patient-level or external validation.','runs':runs,'means':{k:float(np.mean([r[k] for r in runs])) for k in ['accuracy','macro_f1','blackhead_precision','blackhead_recall','blackhead_f1']}};(p/'blackhead_repeated_cv.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
