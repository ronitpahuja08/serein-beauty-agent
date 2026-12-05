"""Version 2 evaluation: nested, repeated, stratified GROUP k-fold (research only).

Run from the tell-m folder after image_v2_features.py:
    python work/image_research/image_v2_evaluate.py [task ...]
Outer: 5-fold StratifiedGroupKFold x 3 repeats (seeds 11, 22, 33) over ALL images of the task.
Inner: 3-fold StratifiedGroupKFold on the outer-training part only; hyperparameters (feature set,
preprocessing, augmentation, test-time flip averaging, classifier, C) are chosen there by macro-F1.
Groups: union of exact image hash with filename source group (acne type) / SCIN case (scin);
exact image hash only for ACNE04. Augmented views always stay with their source image.
Writes work/image_research/image_v2_results_<task>.json, merges into
outputs/beauty-agent/research/image_v2_results.json, and saves the final classifier
(selected on all data) to work/image_research/image_v2_<task>_classifier.joblib.
"""
import os
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('MKL_NUM_THREADS', '1')
import sys, json, time, pathlib, warnings, itertools, collections
import numpy as np, joblib
from joblib import Parallel, delayed
from sklearn.model_selection import StratifiedGroupKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC, SVC

P = pathlib.Path('work/image_research'); OUT = pathlib.Path('outputs/beauty-agent/research')
REPEAT_SEEDS = [11, 22, 33]; N_OUTER = 5; N_INNER = 3; N_BOOT = 2000; N_JOBS = int(os.environ.get('V2_JOBS', '6'))

FEATURE_SETS = {
    'cls': ['dino_cls'],
    'cls_mean': ['dino_cls', 'dino_mean'],
    'cls_mobile': ['dino_cls', 'mobile'],
    'cls_mean_mobile': ['dino_cls', 'dino_mean', 'mobile'],
    'cls_mean_mobile_resnet': ['dino_cls', 'dino_mean', 'mobile', 'resnet'],
}
CLFS = [('lr', .001), ('lr', .01), ('lr', .1), ('svm', .001), ('svm', .01)]


def fit_configs(task=None):
    """Full grid for the two small tasks. For ACNE04 (1,457 images, 4x rows with augmentation) a reduced grid,
    fixed before any ACNE04 result was seen, keeps the run within the CPU budget."""
    cfgs = []
    if task == 'acne04':
        for fs, aug, (clf, C) in itertools.product(['cls', 'cls_mean_mobile', 'cls_mean_mobile_resnet'], ['none', 'aug'], [('lr', .01), ('lr', .1), ('svm', .001)]):
            cfgs.append({'kind': 'single', 'features': fs, 'prep': 'l2std', 'aug': aug, 'clf': clf, 'C': C})
        for aug in ['none', 'aug']:
            cfgs.append({'kind': 'ens3', 'features': 'ens3(dino_cls+mean;mobile;resnet)', 'prep': 'l2std', 'aug': aug, 'clf': 'lr', 'C': .01})
        return cfgs
    for fs, prep, aug, (clf, C) in itertools.product(FEATURE_SETS, ['std', 'l2std'], ['none', 'aug'], CLFS):
        cfgs.append({'kind': 'single', 'features': fs, 'prep': prep, 'aug': aug, 'clf': clf, 'C': C})
    for aug, C in itertools.product(['none', 'aug'], [.001, .01, .1]):   # probability ensemble of per-backbone LR
        cfgs.append({'kind': 'ens3', 'features': 'ens3(dino_cls+mean;mobile;resnet)', 'prep': 'l2std', 'aug': aug, 'clf': 'lr', 'C': C})
    return cfgs


def cfg_name(c):
    return f"{c['kind']}|{c['features']}|{c['prep']}|{c['aug']}|{c['clf']}|C={c['C']}"


def rows(F, blocks, idx, views, prep):
    mats = []
    for v in views:
        parts = []
        for b in blocks:
            a = F[b][idx, v, :].astype(np.float64)
            if prep == 'l2std': a = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-12)
            parts.append(a)
        mats.append(np.concatenate(parts, axis=1))
    return np.concatenate(mats, axis=0)


def fit_part(F, y, tr, blocks, prep, aug, clf, C):
    views = [0, 1, 2, 3] if aug == 'aug' else [0]
    X = rows(F, blocks, tr, views, prep); yy = np.tile(y[tr], len(views))
    sc = StandardScaler().fit(X); X = sc.transform(X)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        if clf == 'lr': m = LogisticRegression(C=C, class_weight='balanced', max_iter=3000, random_state=0)
        elif clf == 'svm': m = LinearSVC(C=C, class_weight='balanced', max_iter=10000, random_state=0)
        elif clf == 'svc_linear': m = SVC(kernel='linear', C=C, class_weight='balanced', random_state=42)
        m.fit(X, yy)
    return {'blocks': blocks, 'prep': prep, 'scaler': sc, 'clf': m}


def fit_model(F, y, tr, c):
    if c['kind'] == 'ens3':
        parts = [fit_part(F, y, tr, b, 'l2std', c['aug'], 'lr', c['C']) for b in (['dino_cls', 'dino_mean'], ['mobile'], ['resnet'])]
    else:
        parts = [fit_part(F, y, tr, FEATURE_SETS[c['features']], c['prep'], c['aug'], c['clf'], c['C'])]
    return {'config': c, 'parts': parts}


def scores(F, model, te, view):
    """Class scores for one view: probabilities (LR, averaged over ensemble parts) or SVM decision values."""
    out = 0
    for p in model['parts']:
        X = p['scaler'].transform(rows(F, p['blocks'], te, [view], p['prep']))
        out = out + (p['clf'].predict_proba(X) if hasattr(p['clf'], 'predict_proba') and not isinstance(p['clf'], SVC) else p['clf'].decision_function(X))
    return out / len(model['parts'])


def job(F, y, tr, te, c):
    m = fit_model(F, y, tr, c)
    return scores(F, m, te, 0), scores(F, m, te, 1)


def tta_pred(s0, s1, tta):
    return np.argmax(s0 if tta == 'none' else (s0 + s1) / 2, axis=1)


# ---------- metrics ----------
def confusion(yt, yp, K):
    return np.bincount(yt * K + yp, minlength=K * K).reshape(K, K)


def from_cm(cm):
    tp = np.diag(cm).astype(float); t = cm.sum(1); pr = cm.sum(0)
    rec = np.divide(tp, t, out=np.zeros_like(tp), where=t > 0); prec = np.divide(tp, pr, out=np.zeros_like(tp), where=pr > 0)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros_like(tp), where=(prec + rec) > 0)
    return {'accuracy': tp.sum() / cm.sum(), 'macro_f1': f1.mean(), 'balanced_accuracy': rec.mean(), 'recall': rec, 'precision': prec, 'f1': f1}


def macro_f1(yt, yp, K):
    return from_cm(confusion(yt, yp, K))['macro_f1']


def report(y, preds, groups, labels, seed=0):
    """preds: list of OOF prediction vectors (one per repeat)."""
    K = len(labels); cms = [confusion(y, p, K) for p in preds]; ms = [from_cm(c) for c in cms]
    per_rep = []
    for r, (cm, m) in enumerate(zip(cms, ms)):
        per_rep.append({'repeat_seed': REPEAT_SEEDS[r] if len(preds) == len(REPEAT_SEEDS) else r,
                        'correct': f"{int(np.trace(cm))}/{int(cm.sum())}", 'accuracy': m['accuracy'], 'macro_f1': m['macro_f1'],
                        'balanced_accuracy': m['balanced_accuracy'],
                        'per_class': {labels[k]: {'recall': f"{int(cm[k, k])}/{int(cm[k].sum())}", 'precision': f"{int(cm[k, k])}/{int(cm[:, k].sum())}",
                                                  'recall_value': m['recall'][k], 'precision_value': m['precision'][k], 'f1': m['f1'][k]} for k in range(K)},
                        'confusion_matrix_rows_true_cols_pred': cm.tolist()})
    # group bootstrap: resample groups, average metric over repeats
    ug = np.unique(groups); members = [np.flatnonzero(groups == g) for g in ug]; rng = np.random.default_rng(seed)
    boot = collections.defaultdict(list)
    for _ in range(N_BOOT):
        idx = np.concatenate([members[i] for i in rng.integers(0, len(ug), len(ug))])
        bm = [from_cm(confusion(y[idx], p[idx], K)) for p in preds]
        for key in ('accuracy', 'macro_f1', 'balanced_accuracy'): boot[key].append(np.mean([b[key] for b in bm]))
        for k in range(K):
            boot['recall_' + labels[k]].append(np.mean([b['recall'][k] for b in bm])); boot['precision_' + labels[k]].append(np.mean([b['precision'][k] for b in bm]))
    ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
    mean = {key: float(np.mean([m[key] for m in ms])) for key in ('accuracy', 'macro_f1', 'balanced_accuracy')}
    summary = {key: {'mean_over_repeats': mean[key], 'ci95_group_bootstrap': ci(boot[key])} for key in mean}
    summary['per_class_mean_over_repeats'] = {labels[k]: {
        'recall': float(np.mean([m['recall'][k] for m in ms])), 'recall_ci95': ci(boot['recall_' + labels[k]]),
        'precision': float(np.mean([m['precision'][k] for m in ms])), 'precision_ci95': ci(boot['precision_' + labels[k]]),
        'f1': float(np.mean([m['f1'][k] for m in ms]))} for k in range(K)}
    summary['accuracy_range_over_repeats'] = [float(min(m['accuracy'] for m in ms)), float(max(m['accuracy'] for m in ms))]
    summary['macro_f1_range_over_repeats'] = [float(min(m['macro_f1'] for m in ms)), float(max(m['macro_f1'] for m in ms))]
    return {'summary': summary, 'per_repeat': per_rep}


# ---------- data ----------
def load(task):
    d = np.load(P / f'v2_features_{task}.npz')
    F = {k: d[k] for k in ('dino_cls', 'dino_mean', 'mobile', 'resnet')}
    labels = sorted({str(v) for v in d['y']}); yi = np.array([labels.index(str(v)) for v in d['y']])
    return d, F, yi, labels, d['groups']


def old_split(task, d, yi, F):
    n = len(yi)
    if task == 'acne_type':
        tr, te = train_test_split(np.arange(n), test_size=.3, random_state=42, stratify=d['y']); desc = 'train_test_split(test_size=.3, random_state=42, stratify=y) over 229 representatives (as in dino_blackhead.py / tune_dino_blackhead.py)'
    elif task == 'scin':
        old = np.load(P / 'scin_dino_features.npz'); assert np.array_equal(old['groups'], d['files'])
        tr, te = next(StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=271).split(old['X'], old['y'], old['hashes'])); desc = 'first fold of StratifiedGroupKFold(4, shuffle, seed 271) on exact hashes (as in scin_evaluate.py)'
    else:
        s = d['split']; tr = np.flatnonzero(s == 'train'); seen = set(d['hashes'][tr])
        te = np.flatnonzero((s == 'test') & np.array([h not in seen for h in d['hashes']])); desc = 'ACNE04 official fold-0 split; test images whose exact hash appears in train removed (as in improve.py)'
    return np.asarray(tr), np.asarray(te), desc


def old_fixed(task, d):
    """The previously selected v1 configuration, on the v1 feature files, for like-for-like comparison."""
    if task == 'acne_type':
        m = np.load(P / 'blackhead_features.npz'); o = np.load(P / 'dino_blackhead_features.npz'); assert np.array_equal(m['files'], d['files'])
        return {'old': np.concatenate([o['X'], m['X']], 1)[:, None, :]}, 'v1 DINO CLS + v1 MobileNet logits, StandardScaler, SVC(kernel=linear, C=0.1, balanced)', ('svc_linear', .1, 'balanced')
    if task == 'scin':
        o = np.load(P / 'scin_dino_features.npz'); return {'old': o['X'][:, None, :]}, 'v1 DINO CLS, StandardScaler, LogisticRegression(C=0.01, balanced)', ('lr', .01, 'balanced')
    a = np.load(P / 'acne_features.npz'); assert np.array_equal(a['y'], np.array([int(v) for v in d['y']])) and np.array_equal(a['split'], d['split'])
    return {'old': a['X'][:, None, :]}, 'v1 MobileNet logits, StandardScaler, LogisticRegression(C=0.01, class_weight={0:1,1:1,2:4,3:1})', ('lr', .01, {0: 1, 1: 1, 2: 4, 3: 1})


def old_fit_predict(Fo, y, tr, te, spec):
    clf, C, w = spec; sc = StandardScaler().fit(Fo['old'][tr, 0]); X = sc.transform(Fo['old'][tr, 0])
    m = LogisticRegression(C=C, class_weight=w, max_iter=3000, random_state=42) if clf == 'lr' else SVC(kernel='linear', C=C, class_weight=w, random_state=42)
    m.fit(X, y[tr]); return m.predict(sc.transform(Fo['old'][te, 0]))


def inner_select(F, y, groups, outer_jobs, cfgs, par):
    """outer_jobs: list of (key, train_idx, inner_seed). Returns per key: best (cfg, tta), inner table."""
    tasks = []
    for key, tr, seed in outer_jobs:
        inner = StratifiedGroupKFold(n_splits=N_INNER, shuffle=True, random_state=seed)
        for f, (a, b) in enumerate(inner.split(tr, y[tr], groups[tr])):
            for ci, c in enumerate(cfgs): tasks.append((key, f, ci, tr[a], tr[b]))
    res = par(delayed(job)(F, y, a, b, cfgs[ci]) for key, f, ci, a, b in tasks)
    K = int(y.max()) + 1
    store = collections.defaultdict(lambda: collections.defaultdict(list))
    for (key, f, ci, a, b), (s0, s1) in zip(tasks, res):
        store[key][ci].append((b, s0, s1))
    out = {}
    for key in store:
        scores_tab = {}
        for ci, lst in store[key].items():
            yt = np.concatenate([y[b] for b, _, _ in lst])
            for tta in ('none', 'flip'):
                yp = np.concatenate([tta_pred(s0, s1, tta) for _, s0, s1 in lst]); scores_tab[(ci, tta)] = macro_f1(yt, yp, K)
        best = max(scores_tab, key=lambda k: (scores_tab[k], -k[0], k[1] == 'none'))
        out[key] = (best, scores_tab)
    return out


def run(task):
    t0 = time.time(); d, F, y, labels, groups = load(task); n = len(y); K = len(labels); cfgs = fit_configs(task)
    print(task, 'n', n, 'groups', len(set(groups)), 'configs', len(cfgs) * 2, flush=True)
    par = Parallel(n_jobs=N_JOBS, backend=os.environ.get('V2_BACKEND', 'threading'))
    # sanity: exact duplicates never split across groups
    hg = collections.defaultdict(set)
    for h, g in zip(d['hashes'], groups): hg[h].add(g)
    assert all(len(v) == 1 for v in hg.values())
    # ----- outer folds -----
    outer = []
    for r, seed in enumerate(REPEAT_SEEDS):
        for f, (tr, te) in enumerate(StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=seed).split(np.zeros(n), y, groups)):
            assert not set(groups[tr]) & set(groups[te]); outer.append(((r, f), tr, te))
    sel = inner_select(F, y, groups, [(k, tr, 1000 + 10 * k[0] + k[1]) for k, tr, te in outer], cfgs, par)
    print(task, 'inner selection done', round(time.time() - t0), 's', flush=True)
    refit = par(delayed(job)(F, y, tr, te, cfgs[sel[k][0][0]]) for k, tr, te in outer)
    preds = [np.full(n, -1) for _ in REPEAT_SEEDS]; chosen = []
    for (k, tr, te), (s0, s1) in zip(outer, refit):
        (ci, tta), tab = sel[k]; preds[k[0]][te] = tta_pred(s0, s1, tta)
        chosen.append({'repeat': k[0], 'fold': k[1], 'config': cfg_name(cfgs[ci]), 'tta': tta, 'inner_macro_f1': tab[(ci, tta)]})
    assert all((p >= 0).all() for p in preds)
    # candidate table: mean inner-CV macro-F1 over the 15 outer folds (optimistic, for comparing options only)
    cand = []
    for ci, c in enumerate(cfgs):
        for tta in ('none', 'flip'):
            v = [sel[k][1][(ci, tta)] for k, _, _ in outer]
            cand.append({'config': cfg_name(c), 'tta': tta, 'mean_inner_macro_f1': float(np.mean(v)), 'times_selected': sum(1 for ch in chosen if ch['config'] == cfg_name(c) and ch['tta'] == tta)})
    cand.sort(key=lambda r: -r['mean_inner_macro_f1'])
    def factor(name, fn):
        vals = collections.defaultdict(list)
        for r in cand: vals[fn(r)].append(r['mean_inner_macro_f1'])
        return {str(k): {'best': float(max(v)), 'mean': float(np.mean(v))} for k, v in vals.items()}
    factors = {'feature_set': factor('fs', lambda r: r['config'].split('|')[1]), 'prep': factor('p', lambda r: r['config'].split('|')[2]),
               'train_augmentation': factor('a', lambda r: r['config'].split('|')[3]), 'tta': factor('t', lambda r: r['tta']),
               'classifier': factor('c', lambda r: r['config'].split('|')[4] + '|' + r['config'].split('|')[5])}
    nested = report(y, preds, groups, labels)
    # old fixed v1 config on the same outer folds (no selection needed: config fixed beforehand)
    Fo, old_desc, spec = old_fixed(task, d)
    old_jobs = par(delayed(old_fit_predict)(Fo, y, tr, te, spec) for k, tr, te in outer)
    opreds = [np.full(n, -1) for _ in REPEAT_SEEDS]
    for (k, tr, te), p in zip(outer, old_jobs): opreds[k[0]][te] = p
    old_nested = report(y, opreds, groups, labels, seed=1)
    maj = collections.Counter(y).most_common(1)[0][0]
    # ----- reused split (not blind) -----
    tr, te, desc = old_split(task, d, y, F); assert not set(d['hashes'][tr]) & set(d['hashes'][te])
    s = inner_select(F, y, groups, [('reused', tr, 4242)], cfgs, par)['reused']; (ci, tta), tab = s
    s0, s1 = job(F, y, tr, te, cfgs[ci]); rp = tta_pred(s0, s1, tta); cm = confusion(y[te], rp, K); m = from_cm(cm)
    op = old_fit_predict(Fo, y, tr, te, spec); ocm = confusion(y[te], op, K); om = from_cm(ocm)
    def split_block(cm, m):
        return {'correct': f"{int(np.trace(cm))}/{int(cm.sum())}", 'accuracy': float(m['accuracy']), 'macro_f1': float(m['macro_f1']),
                'per_class': {labels[k]: {'recall': f"{int(cm[k, k])}/{int(cm[k].sum())}", 'precision': f"{int(cm[k, k])}/{int(cm[:, k].sum())}"} for k in range(K)},
                'confusion_matrix_rows_true_cols_pred': cm.tolist()}
    reused = {'warning': 'This split has been inspected and reused in many earlier experiments; it is NOT a blind test. Reported for continuity only.',
              'split': desc, 'train_n': int(len(tr)), 'test_n': int(len(te)),
              'v2_selected_on_train_only': {'config': cfg_name(cfgs[ci]), 'tta': tta, 'inner_macro_f1': tab[(ci, tta)], **split_block(cm, m)},
              'v1_config_recomputed_here': {'config': old_desc, **split_block(ocm, om)}}
    # ----- final model: select on all data (single 5-fold grouped inner CV), fit on all -----
    fs = inner_select(F, y, groups, [('final', np.arange(n), 777)], cfgs, Parallel(n_jobs=N_JOBS, backend=os.environ.get('V2_BACKEND', 'threading')))['final']
    (fci, ftta), ftab = fs; final = fit_model(F, y, np.arange(n), cfgs[fci])
    joblib.dump({'labels': labels, 'config': cfgs[fci], 'tta': ftta, 'model': final,
                 'feature_note': 'expects features from image_v2_features.py (view 0 = 256-resize centre crop, view 1 = its horizontal flip); research only'},
                P / f'image_v2_{task}_classifier.joblib')
    result = {'task': task, 'n_images': int(n), 'n_groups': int(len(set(groups))), 'labels': labels,
              'class_counts': {labels[k]: int((y == k).sum()) for k in range(K)},
              'grouping': {'acne_type': 'union of exact SHA-256 hash and filename-derived source name (ignoring label folder)', 'scin': 'union of exact SHA-256 hash and SCIN case id',
                           'acne04': 'exact SHA-256 image hash only (no patient ids available)'}[task] + '; groups do not prove patient independence',
              'protocol': f'nested CV: outer {N_OUTER}-fold StratifiedGroupKFold x {len(REPEAT_SEEDS)} repeats (seeds {REPEAT_SEEDS}); inner {N_INNER}-fold StratifiedGroupKFold on outer-train only; selection metric macro-F1; {len(cfgs)} fitted configs x 2 test-time options = {2 * len(cfgs)} candidates; CIs = {N_BOOT} group-bootstrap resamples of out-of-fold predictions, metric averaged over repeats (reflects test-sample variation only, not retraining variation)',
              'nested_cv_v2': nested, 'selected_per_outer_fold': chosen,
              'nested_cv_v1_fixed_config_same_folds': {'config': old_desc, **old_nested},
              'majority_class_baseline': {'class': labels[maj], 'accuracy': float(np.mean(y == maj)), 'correct': f'{int((y == maj).sum())}/{n}'},
              'candidates_mean_inner_macro_f1': cand, 'factor_summary_inner_macro_f1': factors,
              'reused_split_not_blind': reused,
              'final_model': {'config': cfg_name(cfgs[fci]), 'tta': ftta, 'cv_macro_f1_on_all_data_used_for_selection': ftab[(fci, ftta)],
                              'path': str(P / f'image_v2_{task}_classifier.joblib'), 'note': 'its own selection score is optimistic; use nested_cv_v2 as the performance estimate'},
              'runtime_seconds': round(time.time() - t0)}
    (P / f'image_v2_results_{task}.json').write_text(json.dumps(result, indent=2, default=float), encoding='utf8')
    print(task, 'done', round(time.time() - t0), 's', 'nested acc', nested['summary']['accuracy'], 'macroF1', nested['summary']['macro_f1'], flush=True)
    return result


def merge():
    allr = {'note': 'Research-only image classifiers (Serein). Labels are dataset research labels, not diagnoses; no healthy-skin class. Grouping by filename/case/exact hash does not prove patient independence. All numbers produced by image_v2_evaluate.py.', 'tasks': {}}
    for t in ('acne_type', 'scin', 'acne04'):
        f = P / f'image_v2_results_{t}.json'
        if f.exists(): allr['tasks'][t] = json.loads(f.read_text(encoding='utf8'))
    feat_log = {}
    for t in ('acne_type', 'scin', 'acne04'):
        lf = P / f'v2_log_{t}.txt'
        if lf.exists():
            last = [l for l in lf.read_text().splitlines() if l.startswith('{')]
            if last: feat_log[t] = json.loads(last[-1])
    allr['feature_extraction'] = feat_log
    (OUT / 'image_v2_results.json').write_text(json.dumps(allr, indent=2, default=float), encoding='utf8')


if __name__ == '__main__':
    for t in (sys.argv[1:] or ['acne_type', 'scin', 'acne04']): run(t)
    merge()
