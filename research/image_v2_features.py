"""Version 2 feature extraction (research only).

For every image, four views are computed:
  v0 = resize short side to 256 (bicubic), centre crop 224   (same as earlier DINO preprocessing)
  v1 = horizontal flip of v0                                  (used for test-time averaging and augmentation)
  v2 = resize short side to 288, 224 crop at a seeded random offset (mild zoom + shift)
  v3 = horizontal flip of v2
For every view: DINOv2-small CLS token, DINOv2-small mean of the 256 patch tokens,
MobileNet-v2 ImageNet logits and ResNet-50 ImageNet logits.
Note: in v2 MobileNet/ResNet use the same 256-resize/centre-crop as DINO (v1 scripts used a
direct 224 fit), so v2 MobileNet/ResNet features differ slightly from the earlier npz files.

Usage (run from the tell-m folder):  python image_v2_features.py {acne_type|scin|acne04}
Writes work/image_research/v2_features_<task>.npz . No images are copied anywhere.
"""
import sys, io, json, re, time, zipfile, hashlib, pathlib, collections
import numpy as np, onnxruntime as ort
from PIL import Image, ImageOps

P = pathlib.Path('work/image_research')
MEAN = np.array([.485, .456, .406], np.float32); STD = np.array([.229, .224, .225], np.float32)


def resize_short(im, s):
    w, h = im.size; r = s / min(w, h)
    return im.resize((max(s, round(w * r)), max(s, round(h * r))), Image.Resampling.BICUBIC)


def views(im, seed):
    v0 = ImageOps.fit(resize_short(im, 256), (224, 224), method=Image.Resampling.BICUBIC)
    big = resize_short(im, 288); w, h = big.size; rng = np.random.default_rng(seed)
    x = int(rng.integers(0, w - 224 + 1)); y = int(rng.integers(0, h - 224 + 1))
    v2 = big.crop((x, y, x + 224, y + 224))
    out = [v0, ImageOps.mirror(v0), v2, ImageOps.mirror(v2)]
    a = np.stack([(np.asarray(v, np.float32) / 255 - MEAN) / STD for v in out]).transpose(0, 3, 1, 2)
    return np.ascontiguousarray(a, dtype=np.float32)


def sessions():
    o = ort.SessionOptions(); o.intra_op_num_threads = 4; o.inter_op_num_threads = 1
    mk = lambda n: ort.InferenceSession(str(P / n), sess_options=o, providers=['CPUExecutionProvider'])
    return mk('dinov2-small.onnx'), mk('mobilenetv2.onnx'), mk('resnet50.onnx')


def featurize(sess, batch):
    dino, mob, res = sess
    hs = dino.run(None, {'pixel_values': batch})[0]            # [4,257,384]
    cls = hs[:, 0, :]; mean = hs[:, 1:, :].mean(axis=1)
    m = np.stack([mob.run(None, {'data': batch[i:i + 1]})[0][0] for i in range(len(batch))])
    r = res.run(None, {'data': batch})[0]
    return cls, mean, m, r


class UF:
    def __init__(s): s.p = {}
    def f(s, a):
        s.p.setdefault(a, a)
        while s.p[a] != a: s.p[a] = s.p[s.p[a]]; a = s.p[a]
        return a
    def u(s, a, b): s.p[s.f(a)] = s.f(b)


def iterate(task):
    """Yields (image_bytes_or_path, label, raw_group_keys, meta) in a fixed order."""
    if task == 'acne_type':
        d = np.load(P / 'blackhead_features.npz'); z = zipfile.ZipFile(P / 'acne_type.zip')
        for f, lab in zip(d['files'], d['y']):
            f = str(f); a = f.split('/')
            name = re.sub(r'[^a-z0-9]', '', re.sub(r'\.rf\.[a-z0-9]+(?=\.)', '', a[-1], flags=re.I).lower())
            yield z.read(f), str(lab), ['name:' + name], {'file': f}
    elif task == 'scin':
        base = np.load(P / 'scin_dino_features.npz')
        for key, lab in zip(base['groups'], base['y']):
            yield (P / 'scin_images' / (str(key) + '.img')).read_bytes(), str(lab), ['case:' + str(key)], {'file': str(key)}
    elif task == 'acne04':
        import pyarrow.parquet as pq
        for f in sorted(P.glob('acne04-shard*.parquet')):
            for b in pq.ParquetFile(f).iter_batches(columns=['file_name', 'level', 'split', 'image'], batch_size=20):
                for r in b.to_pylist():
                    yield r['image']['bytes'], int(r['level']), [], {'file': r['file_name'], 'split': r['split']}


def main(task):
    sess = sessions(); cols = collections.defaultdict(list); t = time.time(); keys = []
    for i, (raw, lab, gk, meta) in enumerate(iterate(task)):
        h = hashlib.sha256(raw).hexdigest()
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        cls, mean, m, r = featurize(sess, views(im, seed=1000 + i))
        for k, v in (('dino_cls', cls), ('dino_mean', mean), ('mobile', m), ('resnet', r)): cols[k].append(v.astype(np.float32))
        cols['y'].append(lab); cols['hash'].append(h); cols['file'].append(meta['file']); cols['split'].append(meta.get('split', ''))
        keys.append(['hash:' + h] + gk)
        if (i + 1) % 50 == 0: print(task, i + 1, 'images', round(time.time() - t), 's', flush=True)
    uf = UF()
    for ks in keys:
        for k in ks[1:]: uf.u(ks[0], k)
    roots = [uf.f(ks[0]) for ks in keys]; ids = {r: j for j, r in enumerate(dict.fromkeys(roots))}
    groups = np.array([ids[r] for r in roots])
    out = {k: np.stack(v) for k, v in cols.items() if k in ('dino_cls', 'dino_mean', 'mobile', 'resnet')}
    np.savez_compressed(P / f'v2_features_{task}.npz', **out, y=np.array(cols['y']), groups=groups,
                        hashes=np.array(cols['hash']), files=np.array(cols['file']), split=np.array(cols['split']))
    print(json.dumps({'task': task, 'n': len(groups), 'n_groups': int(len(ids)), 'n_unique_hashes': len(set(cols['hash'])),
                      'seconds': round(time.time() - t)}), flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
