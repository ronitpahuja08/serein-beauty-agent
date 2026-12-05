"""Stream ACNE04 from Hugging Face without storing the 1.13 GB parquet files (research only).

Reads one parquet row group at a time over HTTP range requests, shrinks each photo so its short
side is 640 px, and writes small JPEGs plus a labels CSV. Disk use is ~100-150 MB instead of 1.13 GB.
ACNE04 is academic-use only (https://github.com/xpwu95/LDL); the output folder must stay out of git.

Usage: python research/acne04_stream.py OUT_DIR
"""
import csv, hashlib, io, pathlib, sys
import fsspec, pyarrow.parquet as pq
from PIL import Image

BASE = 'https://huggingface.co/datasets/Horoboy/ACNE04/resolve/main/data/train-0000{}-of-00003.parquet'
COLS = ['file_name', 'level', 'lesion_count_label', 'split', 'fold_0_split', 'image']


def main(out):
    out = pathlib.Path(out); (out / 'img').mkdir(parents=True, exist_ok=True)
    with open(out / 'labels.csv', 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['file', 'level', 'lesion_count_label', 'split', 'fold_0_split', 'sha256'])
        n = 0
        for shard in range(3):
            with fsspec.open(BASE.format(shard), block_size=2 ** 22).open() as f:
                p = pq.ParquetFile(f)
                for g in range(p.metadata.num_row_groups):
                    for r in p.read_row_group(g, columns=COLS).to_pylist():
                        raw = r['image']['bytes']
                        im = Image.open(io.BytesIO(raw)).convert('RGB')
                        s = 640 / min(im.size)
                        if s < 1: im = im.resize((round(im.width * s), round(im.height * s)), Image.Resampling.LANCZOS)
                        im.save(out / 'img' / r['file_name'], quality=92)
                        w.writerow([r['file_name'], r['level'], r['lesion_count_label'], r['split'], r['fold_0_split'],
                                    hashlib.sha256(raw).hexdigest()])
                        n += 1
                    print(f'shard {shard} group {g}: {n} images', flush=True)
    print('done', n)


if __name__ == '__main__':
    main(sys.argv[1])
