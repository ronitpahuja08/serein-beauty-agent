"""Expand the saved Open Beauty Facts catalogue from its published TSV export."""
import argparse
import csv
from datetime import date
import json
from pathlib import Path
import re

EXPORT = 'https://fr.openbeautyfacts.org/data/fr.openbeautyfacts.org.products.csv'
TARGET = 1200
PRODUCTS = Path(__file__).resolve().parent / 'data' / 'products.json'
SKINCARE = re.compile(r'cleanser|face[ -]?wash|face (?:gel|cream|mask|lotion)|moisturi[sz]|sunscreen|\bspf\b|serum|micellar|toner|body lotion|body cream|facial', re.I)


def clean(text, limit=3000):
    return ' '.join(re.sub(r'[\[\]<>\x00-\x1f\x7f]', ' ', text or '').split())[:limit]


def expand(export):
    previous = json.loads(PRODUCTS.read_text(encoding='utf-8'))
    existing = {p['id']:p for p in previous}
    options = {}
    with open(export, encoding='utf-8-sig', newline='') as source:
        csv.field_size_limit(4_000_000)
        for row in csv.DictReader(source, delimiter='\t'):
            code = (row.get('code') or '').strip()
            name = clean(row.get('product_name'),200)
            brand = clean((row.get('brands_tags') or '').split(',')[0],100).removeprefix('xx:').replace('-',' ')
            categories = clean(row.get('categories_tags'),500)
            ingredients = clean(row.get('ingredients_text'))
            if code in existing or not re.fullmatch(r'\d{8,14}',code) or not name or brand.lower() in ('','unknown','null'):
                continue
            if not SKINCARE.search(name+' '+categories.replace('-',' ')) or len(ingredients)<35 or ingredients.count(',')<3:
                continue
            india = 'en:india' in (row.get('countries_tags') or '').split(',')
            size = clean(row.get('quantity'),50)
            rec = {'id':code,'name':name,'brand':brand.title(),'size':size,'ingredients':ingredients,
                   'categories':categories,'india_tagged':india,'source_url':f'https://world.openbeautyfacts.org/product/{code}',
                   'source':'Open Beauty Facts','retrieved_at':date.today().isoformat(),'image_url':''}
            score = (india, bool(SKINCARE.search(name)), bool(size), len(ingredients)>100)
            options[code] = (score,rec)
    added = [p for _,p in sorted(options.values(),key=lambda x:x[0],reverse=True)[:max(0,TARGET-len(previous))]]
    if len(previous)+len(added)<TARGET:
        raise SystemExit(f'Insufficient matching source records ({len(previous)+len(added)}); catalogue unchanged')
    PRODUCTS.write_text(json.dumps(previous+added,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(f'{len(previous)+len(added)} unique barcode records. Added {len(added)}. Source: {EXPORT}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export',help='Path to the downloaded Open Beauty Facts TSV')
    expand(parser.parse_args().export)
