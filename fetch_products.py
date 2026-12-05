"""Refresh the product snapshot from the public Open Beauty Facts search endpoint.

Records are community-contributed. `india_tagged` only means an Open Beauty Facts
contributor tagged India as a country of sale; it is not verified availability.
"""
import json, urllib.request, urllib.parse, datetime, time
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'data' / 'products.json'
GLOBAL_BRANDS = ['cerave', 'cetaphil', 'nivea', 'the ordinary', 'neutrogena', 'minimalist', 'plum', 'simple']
INDIAN_BRANDS = ['mamaearth', 'himalaya', 'biotique', 'lakme', 'dot & key', 'the derma co', 'ponds',
                 'lotus herbals', 'foxtale', 'wow skin science', "re'equil", 'nykaa']
FIELDS = 'code,product_name,product_name_en,brands,quantity,ingredients_text,ingredients_text_en,categories,countries_tags,image_front_small_url'


def search(brand):
    params = urllib.parse.urlencode({'search_terms': brand, 'search_simple': '1', 'action': 'process',
                                     'json': '1', 'page_size': '50', 'fields': FIELDS})
    req = urllib.request.Request('https://world.openbeautyfacts.org/cgi/search.pl?' + params,
                                 headers={'User-Agent': 'StudentBeautyPrototype/1.0 (academic local prototype)'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r).get('products', [])


def main():
    seen = {}
    today = datetime.date.today().isoformat()
    for brand in GLOBAL_BRANDS + INDIAN_BRANDS:
        try:
            items = search(brand)
        except Exception as e:  # network/provider failure: keep going, report it
            print(brand, 'FAILED', e, flush=True); continue
        for x in items:
            name = x.get('product_name_en') or x.get('product_name') or ''
            ing = x.get('ingredients_text_en') or x.get('ingredients_text') or ''
            code = x.get('code', ''); b = x.get('brands', '')
            if not (name and code and ing and b):
                continue
            key = brand.split()[0].replace("'", '')
            if key not in (b + ' ' + name).lower().replace("'", '') and brand != 'the ordinary':
                continue
            india = 'en:india' in (x.get('countries_tags') or [])
            if brand in INDIAN_BRANDS and not india:
                continue  # only keep India-tagged records for the added brands
            seen[code] = {'id': code, 'name': name, 'brand': b, 'size': x.get('quantity', ''), 'ingredients': ing[:3000],
                          'categories': x.get('categories', ''), 'india_tagged': india,
                          'source_url': 'https://world.openbeautyfacts.org/product/' + code,
                          'source': 'Open Beauty Facts', 'retrieved_at': today,
                          'image_url': x.get('image_front_small_url', '')}
        print(brand, len(seen), flush=True)
        time.sleep(1)  # be polite to the public API
    OUT.write_text(json.dumps(list(seen.values()), ensure_ascii=False, indent=2), encoding='utf8')
    print('saved', len(seen))


if __name__ == '__main__':
    main()
