"""End-to-end fine-tuning on ACNE04 severity (research only; not diagnosis).

Previous experiments froze ImageNet/DINO backbones at 224 px and trained a linear head (~72%).
Here a pretrained ConvNeXt is fine-tuned end to end at higher resolution so small lesions survive,
with an auxiliary lesion-count regression head (ACNE04 grades are binned lesion counts; the count is
only a training target and is never an input at test time).

Protocol (official fold 0):
  * test = official fold-0 test minus the 12 exact-hash duplicates of training images (280 images).
    The test set is evaluated ONCE, after training, with the checkpoint chosen on validation.
  * validation = stratified 15% of the official training part (exact-hash grouped); used for
    epoch / head selection only.
Usage: python research/acne04_finetune.py DATA_DIR OUT_DIR [--model convnext_tiny.fb_in22k_ft_in1k]
       [--size 512] [--epochs 30] [--seed 0]
DATA_DIR is the output of acne04_stream.py. Writes OUT_DIR/result.json and OUT_DIR/best.pt.
"""
import argparse, csv, io, json, pathlib, random, time
import numpy as np, timm, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from torchvision import transforms as T

MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
COUNT_MAX = 65.0
BINS = [5.5, 20.5, 46.5]          # count -> grade boundaries observed in the labels (1-5, 6-20, 21-42, 51-65)


class DS(torch.utils.data.Dataset):
    def __init__(s, rows, d, tf): s.rows, s.d, s.tf = rows, d, tf
    def __len__(s): return len(s.rows)
    def __getitem__(s, i):
        r = s.rows[i]
        im = Image.open(s.d / 'img' / r['file']).convert('RGB')
        return s.tf(im), int(r['level']), float(r['lesion_count_label']) / COUNT_MAX


class Net(nn.Module):
    def __init__(s, name):
        super().__init__()
        s.b = timm.create_model(name, pretrained=True, num_classes=0)
        s.cls = nn.Linear(s.b.num_features, 4); s.reg = nn.Linear(s.b.num_features, 1)
    def forward(s, x):
        f = s.b(x); return s.cls(f), s.reg(f).squeeze(1)


def split(rows, seed):
    test = [r for r in rows if r['fold_0_split'] == 'test']
    train = [r for r in rows if r['fold_0_split'] == 'train']
    tr_h = {r['sha256'] for r in train}
    test = [r for r in test if r['sha256'] not in tr_h]
    sgkf = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=seed)   # ~15% validation
    tri, vai = next(sgkf.split(train, [r['level'] for r in train], [r['sha256'] for r in train]))
    return [train[i] for i in tri], [train[i] for i in vai], test


@torch.no_grad()
def predict(model, loader, dev):
    model.eval(); P, C, Y = [], [], []
    for x, y, _ in loader:
        x = x.to(dev)
        l1, c1 = model(x); l2, c2 = model(torch.flip(x, dims=[3]))      # flip test-time averaging
        P.append(((F.softmax(l1, 1) + F.softmax(l2, 1)) / 2).cpu()); C.append(((c1 + c2) / 2).cpu()); Y.append(y)
    p, c, y = torch.cat(P).numpy(), torch.cat(C).numpy() * COUNT_MAX, torch.cat(Y).numpy()
    return {'cls': p.argmax(1), 'count': np.digitize(c, BINS), 'prob': p}, y


def metrics(pred, y):
    return {'accuracy': float((pred == y).mean()), 'correct': int((pred == y).sum()), 'n': int(len(y)),
            'macro_f1': float(f1_score(y, pred, average='macro')),
            'per_class_recall': [float(((pred == k) & (y == k)).sum() / max((y == k).sum(), 1)) for k in range(4)],
            'confusion': confusion_matrix(y, pred, labels=[0, 1, 2, 3]).tolist()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data'); ap.add_argument('out')
    ap.add_argument('--model', default='convnext_tiny.fb_in22k_ft_in1k')
    ap.add_argument('--size', type=int, default=512); ap.add_argument('--epochs', type=int, default=30)
    ap.add_argument('--bs', type=int, default=16); ap.add_argument('--lr', type=float, default=1e-4)
    ap.add_argument('--count_w', type=float, default=1.0); ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args()
    random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed)
    d, out = pathlib.Path(a.data), pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(d / 'labels.csv')))
    tr, va, te = split(rows, a.seed)
    dev = 'mps' if torch.backends.mps.is_available() else ('cuda' if torch.cuda.is_available() else 'cpu')
    s = a.size
    tf_tr = T.Compose([T.RandomResizedCrop(s, scale=(0.5, 1.0), ratio=(0.8, 1.25)), T.RandomHorizontalFlip(),
                       T.RandomRotation(10), T.ColorJitter(0.2, 0.2, 0.1, 0.02), T.ToTensor(), T.Normalize(MEAN, STD)])
    tf_te = T.Compose([T.Resize(s), T.CenterCrop(s), T.ToTensor(), T.Normalize(MEAN, STD)])
    L = lambda rs, tf, sh: torch.utils.data.DataLoader(DS(rs, d, tf), batch_size=a.bs, shuffle=sh, num_workers=4,
                                                       persistent_workers=True, drop_last=sh)
    ltr, lva, lte = L(tr, tf_tr, True), L(va, tf_te, False), L(te, tf_te, False)

    model = Net(a.model).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.05)
    steps = a.epochs * len(ltr)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps, pct_start=0.1)
    best, hist, t0, start = (-1, None, None), [], time.time(), 0
    if (out / 'last.pt').exists():                                      # resume after an interruption
        ck = torch.load(out / 'last.pt', map_location=dev, weights_only=False)
        model.load_state_dict(ck['model']); opt.load_state_dict(ck['opt']); sched.load_state_dict(ck['sched'])
        best, hist, start = tuple(ck['best']), ck['hist'], ck['epoch']
        torch.set_rng_state(ck['rng']); print('resumed after epoch', start, flush=True)
    for ep in range(start, a.epochs):
        model.train(); tot = 0
        for x, y, c in ltr:
            x, y, c = x.to(dev), y.to(dev), c.float().to(dev)
            lo, co = model(x)
            loss = F.cross_entropy(lo, y, label_smoothing=0.1) + a.count_w * F.smooth_l1_loss(co, c, beta=0.05)
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tot += loss.item()
        pv, yv = predict(model, lva, dev)
        acc = {h: float((pv[h] == yv).mean()) for h in ('cls', 'count')}
        hist.append({'epoch': ep + 1, 'loss': tot / len(ltr), 'val_acc': acc, 'sec': round(time.time() - t0)})
        print(json.dumps(hist[-1]), flush=True)
        h = max(acc, key=acc.get)
        if acc[h] > best[0]:
            best = (acc[h], h, ep + 1); torch.save(model.state_dict(), out / 'best.pt')
        torch.save({'model': model.state_dict(), 'opt': opt.state_dict(), 'sched': sched.state_dict(), 'best': best,
                    'hist': hist, 'epoch': ep + 1, 'rng': torch.get_rng_state()}, out / 'last.pt')

    model.load_state_dict(torch.load(out / 'best.pt', map_location=dev))
    pt, yt = predict(model, lte, dev)                                   # the single test evaluation
    res = {'args': vars(a), 'device': dev, 'n_train': len(tr), 'n_val': len(va), 'n_test': len(te),
           'selected': {'val_acc': best[0], 'head': best[1], 'epoch': best[2]},
           'test_selected_head': metrics(pt[best[1]], yt),
           'test_other_head_for_reference': metrics(pt['count' if best[1] == 'cls' else 'cls'], yt),
           'history': hist, 'train_seconds': round(time.time() - t0)}
    json.dump(res, open(out / 'result.json', 'w'), indent=1)
    print(json.dumps({k: res[k] for k in ('selected', 'n_test')}), json.dumps(res['test_selected_head']))


if __name__ == '__main__':
    main()
