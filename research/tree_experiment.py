"""Exploratory grouped out-of-fold tree baselines on frozen DINO features.

Uses already studied data, not an independent validation or clinical model.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path('work/image_research')
OUT = Path('outputs/beauty-agent/research/tree_results.json')
report = {'note':'Pre-specified exploratory fixed configurations, 5 grouped folds, reused datasets; no patient independence, healthy class or clinical validation.', 'tasks':{}}
for task in ('acne_type','scin','acne04'):
    data = np.load(ROOT / ('v2_features_' + task + '.npz'), allow_pickle=True)
    X, y, groups = data['dino_cls'][:,0,:], data['y'], data['groups']
    methods = {'logistic':lambda:make_pipeline(StandardScaler(),LogisticRegression(C=.01,class_weight='balanced',max_iter=2000)),
               'extra_trees':lambda:ExtraTreesClassifier(n_estimators=200,min_samples_leaf=2,class_weight='balanced',random_state=23,n_jobs=2),
               'random_forest':lambda:RandomForestClassifier(n_estimators=200,min_samples_leaf=2,class_weight='balanced',random_state=23,n_jobs=2)}
    preds = {name:np.empty_like(y) for name in methods}
    cv = StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=117)
    for train,test in cv.split(X,y,groups):
        for name, factory in methods.items():
            preds[name][test] = factory().fit(X[train],y[train]).predict(X[test])
    labels = np.unique(y)
    report['tasks'][task] = {'n':len(y),'labels':[str(x) for x in labels], 'models':{name:{'accuracy':accuracy_score(y,p), 'macro_f1':f1_score(y,p,average='macro',zero_division=0), 'confusion':confusion_matrix(y,p,labels=labels).tolist()} for name,p in preds.items()}}
    OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(task,{k:round(v['accuracy'],3) for k,v in report['tasks'][task]['models'].items()},flush=True)
