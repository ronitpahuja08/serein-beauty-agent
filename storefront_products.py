"""Read variant information from supported public Shopify storefronts."""
from datetime import datetime, timezone
from urllib.parse import urlsplit
import re

import requests
from turn_metrics import call, submit
from online_products import ProductLookupError, clean

STORES = {'plumgoodness.com', 'beminimalist.co'}


def fetch_storefront_product(url):
    try:
        parsed = urlsplit(url.strip())
        host = parsed.hostname
        path = re.fullmatch(r'/(?:collections/[a-z0-9-]+/)?products/([a-z0-9-]+)/?', parsed.path)
        valid = parsed.scheme == 'https' and host in STORES and parsed.netloc == host and path
    except ValueError:
        valid = False
    if not valid:
        raise ProductLookupError('Paste an HTTPS product link from Plum or Minimalist.')
    page = f'https://{host}/products/{path[1]}'
    try:
        response = call(requests.get, page + '.js', timeout=8, allow_redirects=False,
                                headers={'User-Agent':'SereinStudentProject/1.0'})
        if response.status_code != 200:
            raise ProductLookupError('The storefront could not provide this product.')
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ProductLookupError('The storefront could not provide this product.') from exc
    if not isinstance(data, dict) or not isinstance(data.get('title'), str):
        raise ProductLookupError('The storefront returned an unrecognised record.')
    variants = data.get('variants')
    rows = []
    for variant in (variants[:20] if isinstance(variants, list) else []):
        if not isinstance(variant, dict):
            continue
        stock = variant.get('available')
        rows.append({'Variant':clean(variant.get('title')) or 'Unknown',
                     'SKU':clean(variant.get('sku')) or 'Unknown',
                     'Stock shown by brand':('In stock' if stock else 'Out of stock') if isinstance(stock, bool) else 'Unknown'})
    return {'title':clean(data['title']), 'brand':clean(data.get('vendor')) or host,
            'variants':rows,'url':page,'checked':datetime.now(timezone.utc).isoformat(timespec='seconds')}
