"""Exploratory grouped out-of-fold confidence/coverage experiment; not clinical.

From the workspace root, run with numpy and scikit-learn installed. Inputs stay
in work/image_research; no photographs are needed or distributed here.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')
import json
from pathlib import Path
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

ROOT = Path('work/image_research')
OUT = Path('outputs/beauty-agent/research/confidence_results.json')
results = {'warning': 'Exploratory, data reused; confidence is uncalibrated. Not diagnosis. Groups do not prove patient independence. No healthy or unrelated class.', 'tasks': {}}
for task in ('acne_type', 'scin', 'acne04'):
    data = np.load(ROOT / ('v2_features_' + task + '.npz'), allow_pickle=True)
    X, y, groups = data['dino_cls'][:, 0, :], data['y'], data['groups']
    probs = np.zeros((len(y), len(np.unique(y))))
    classes = np.unique(y)
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=77)
    for train, test in folds.split(X, y, groups):
        model = make_pipeline(StandardScaler(), LogisticRegression(C=.01, class_weight='balanced', max_iter=3000))
        model.fit(X[train], y[train])
        assert np.array_equal(model.classes_, classes)
        probs[test] = model.predict_proba(X[test])
    pred = classes[probs.argmax(axis=1)]
    confidence = probs.max(axis=1)
    rows = []
    for threshold in (0, .5, .6, .7, .8, .9):
        chosen = confidence >= threshold
        n = int(chosen.sum()); correct = int(np.sum((pred == y) & chosen))
        rows.append({'threshold':threshold, 'accepted':n, 'total':len(y), 'coverage':n/len(y),
                     'correct_accepted':correct, 'accuracy_accepted':correct/n if n else None,
                     'per_class': {str(c): {'accepted':int(np.sum(chosen & (y == c))),
                       'total':int(np.sum(y == c)), 'correct':int(np.sum(chosen & (y == c) & (pred == y)))} for c in classes}})
    results['tasks'][task] = {'protocol':'one 5-fold stratified group CV, seed 77; DINO CLS features; scaled balanced logistic regression, C=.01; thresholds prespecified', 'rows':rows}
    print(task, [(r['threshold'],r['accepted'],r['correct_accepted']) for r in rows], flush=True)
OUT.write_text(json.dumps(results, indent=2), encoding='utf-8')
