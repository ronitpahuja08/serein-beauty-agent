"""Exploratory nested group-CV on frozen features; no patient-level validation.

Run from the workspace root with numpy/scikit-learn and the local v2 feature
files. Images and fitted classifiers are not copied into this repository.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression

ROOT = Path('work/image_research')
OUT = Path('outputs/beauty-agent/research/nonlinear_results.json')
configs = [('linear', .01), ('rbf', .1), ('rbf', 1), ('rbf', 10)]

def model(config):
    kind, c = config
    clf = LogisticRegression(C=c, class_weight='balanced', max_iter=2000) if kind == 'linear' else SVC(C=c, kernel='rbf', class_weight='balanced', gamma='scale')
    return make_pipeline(StandardScaler(), clf)

report = {'limitations':'Exploratory, same datasets used previously; no external holdout, healthy class, or proven patient independence. Not clinical.', 'tasks':{}}
for task in ('acne_type', 'scin', 'acne04'):
    data = np.load(ROOT / ('v2_features_' + task + '.npz'), allow_pickle=True)
    x, y, groups = data['dino_cls'][:, 0, :], data['y'], data['groups']
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=117)
    preds, baseline = np.empty_like(y), np.empty_like(y)
    choices = []
    for fold, (train, test) in enumerate(outer.split(x, y, groups)):
        inner = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=17)
        scores = []
        for config in configs:
            vals = []
            for a, b in inner.split(x[train], y[train], groups[train]):
                fit = model(config).fit(x[train][a], y[train][a])
                vals.append(f1_score(y[train][b], fit.predict(x[train][b]), average='macro', zero_division=0))
            scores.append(float(np.mean(vals)))
        chosen = configs[int(np.argmax(scores))]
        preds[test] = model(chosen).fit(x[train], y[train]).predict(x[test])
        baseline[test] = model(configs[0]).fit(x[train], y[train]).predict(x[test])
        choices.append({'fold':fold, 'chosen':list(chosen), 'inner_macro_f1':scores})
    labels = np.unique(y)
    def metrics(p):
        return {'accuracy':accuracy_score(y,p), 'macro_f1':f1_score(y,p,average='macro',zero_division=0), 'confusion':confusion_matrix(y,p,labels=labels).tolist()}
    report['tasks'][task] = {'n':len(y), 'labels':[str(v) for v in labels], 'protocol':'five-fold group outer CV, seed 117; three-fold group inner selection by macro F1; frozen DINO CLS; scaling inside training folds', 'selected':metrics(preds), 'linear_baseline':metrics(baseline), 'folds':choices}
    print(task, report['tasks'][task]['selected']['accuracy'], report['tasks'][task]['linear_baseline']['accuracy'], flush=True)
    OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
