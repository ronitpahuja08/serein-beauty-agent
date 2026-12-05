"""Read-only on-demand Open Beauty Facts product lookup.

Results are candidate records, not verified equivalents or medical advice.
"""
from datetime import datetime, timezone
import re
import requests
from turn_metrics import call, submit

ENDPOINT = 'https://world.openbeautyfacts.org/cgi/search.pl'
FIELDS = 'code,product_name,product_name_en,brands,quantity,ingredients_text,ingredients_text_en,categories,countries_tags'

class ProductLookupError(Exception):
    pass

def clean(value, limit=300):
    value = re.sub(r'[\x00-\x1f\x7f\[\]<>]', ' ', str(value or ''))
    return re.sub(r'\s+', ' ', value).strip()[:limit]

def search_products(query):
    query = str(query or '').strip()
    if not 3 <= len(query) <= 160:
        raise ProductLookupError('Enter a product name between 3 and 160 characters.')
    try:
        response = call(requests.get, ENDPOINT, params={'search_terms':query,'search_simple':'1','action':'process',
                                  'json':'1','page_size':'8','fields':FIELDS},
                                headers={'User-Agent':'SereinStudentProject/1.0 (academic beauty assistant)'},timeout=15)
        response.raise_for_status()
        body = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ProductLookupError('Online product search is temporarily unavailable.') from exc
    if not isinstance(body,dict) or not isinstance(body.get('products'),list):
        raise ProductLookupError('The product source returned an unexpected response.')
    observed = datetime.now(timezone.utc).isoformat(timespec='seconds')
    rows=[]; seen=set()
    for item in body['products'][:8]:
        if not isinstance(item,dict): continue
        barcode=str(item.get('code') or '')
        name=clean(item.get('product_name_en') or item.get('product_name'))
        if not re.fullmatch(r'\d{4,18}',barcode) or not name or barcode in seen: continue
        seen.add(barcode)
        rows.append({'id':barcode,'name':name,'brand':clean(item.get('brands')) or 'Unknown',
                     'size':clean(item.get('quantity')) or 'Unknown',
                     'ingredients':clean(item.get('ingredients_text_en') or item.get('ingredients_text'),3000),
                     'categories':clean(item.get('categories')),'source_url':f'https://world.openbeautyfacts.org/product/{barcode}',
                     'retrieved_at':observed})
    return rows
