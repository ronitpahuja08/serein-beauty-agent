"""Read-only, no-key PriceInIndia search; results are not checkout quotes."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import math
import re
import requests
from turn_metrics import call, submit
from price_sources import PriceSourceError, _https_url
from online_products import clean

ENDPOINT = 'https://mcp.priceinindia.website/mcp'

def variant_warnings(items):
    """Flag visible conflicts; incomplete provider titles cannot establish identity."""
    quantities, strengths = set(), set()
    for item in items:
        title = item.get('title') or ''
        for value, unit in re.findall(r'(?i)\b(\d+(?:\.\d+)?)\s*(ml|g|gm|grams?)\b', title):
            quantities.add((Decimal(value), 'ml' if unit.lower() == 'ml' else 'g'))
        for value in re.findall(r'(?<!\d)(\d+(?:\.\d+)?)\s*%', title):
            strengths.add(Decimal(value))
    warnings = []
    if len(quantities) > 1: warnings.append('Selected listing titles contain different quantities or units; check pack sizes carefully.')
    if len(strengths) > 1: warnings.append('Selected listing titles contain different percentages; check formulations carefully.')
    if any(re.search(r'(?i)\b(?:bundle|combo|pack of\s*[2-9]|set of\s*[2-9])\b', item.get('title') or '') for item in items):
        warnings.append('A selected title may be a bundle or multipack; check each listing carefully.')
    return warnings

def search_current_prices(query):
    query = query.strip()
    if not 2 <= len(query) <= 200:
        raise PriceSourceError('Enter a product query between 2 and 200 characters.')
    payload = {'jsonrpc':'2.0','id':1,'method':'tools/call',
               'params':{'name':'search_products','arguments':{'query':query,'per_page':20}}}
    try:
        response = call(requests.post, ENDPOINT, json=payload, headers={'Accept':'application/json, text/event-stream'}, timeout=25)
        response.raise_for_status()
        body = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise PriceSourceError('PriceInIndia could not be reached or returned unreadable data.') from exc
    if not isinstance(body, dict) or body.get('error') or not isinstance(body.get('result'), dict):
        raise PriceSourceError('PriceInIndia returned an unexpected response.')
    result = body['result']
    content = result.get('structuredContent')
    if result.get('isError') or not isinstance(content, dict) or not isinstance(content.get('products'), list):
        raise PriceSourceError('PriceInIndia did not return a valid product list.')
    rows = []
    for item in content['products'][:20]:
        if not isinstance(item, dict): continue
        value = item.get('price')
        try:
            p = Decimal(str(value)) if type(value) in (int, float) else None
            price = p if p is not None and p.is_finite() and p > 0 else None
        except InvalidOperation:
            price = None
        stamp = item.get('lastUpdated'); observed = None; age = None
        if type(stamp) in (int, float) and math.isfinite(stamp):
            try:
                dt = datetime.fromtimestamp(stamp, timezone.utc)
                delta = (datetime.now(timezone.utc) - dt).total_seconds() / 3600
                if delta >= -0.0833: observed, age = dt.isoformat(), max(delta, 0)
            except (ValueError, OverflowError, OSError): pass
        stock = item.get('outOfStock')
        rows.append({'barcode':str(item.get('barcode') or item.get('gtin') or '')[:32],
                     'sku':str(item.get('sku') or '')[:80],
                     'delivery':item.get('deliveryFee') if type(item.get('deliveryFee')) in (int,float) else None,
                     'title':clean(item.get('title'),180) or 'Unnamed listing',
                     'store':clean(item.get('store'),80) or 'Unknown',
                     'price':price, 'currency':item.get('currency'), 'observed_at':observed, 'age_hours':age,
                     'in_stock':not stock if type(stock) is bool else None, 'url':_https_url(item.get('productUrl')),
                     'image_url':_https_url(item.get('imageUrl')),
                     'source_url':_https_url(item.get('productPageUrl'))})
    return rows

def compare_selected(items, now=None):
    """Sort explicitly selected observations, excluding unusable prices.

    The caller must establish variant identity. This ranks item prices only;
    it cannot establish a cheapest delivered or current checkout price.
    """
    now = now or datetime.now(timezone.utc)
    eligible, excluded = [], []
    for item in items:
        reason = None
        price = item.get('price')
        if not isinstance(price, Decimal) or not price.is_finite() or price <= 0:
            reason = 'Price unknown'
        elif item.get('currency') != 'INR':
            reason = 'Currency unknown or not INR'
        elif item.get('in_stock') is not True:
            reason = 'Stock unknown or unavailable'
        else:
            try:
                observed = datetime.fromisoformat(item.get('observed_at') or '')
                if observed.tzinfo is None: raise ValueError('missing timezone')
                age = (now - observed).total_seconds()
                if age < -300 or age > 48 * 3600: reason = 'Observation old or unknown'
            except (ValueError, TypeError, OverflowError):
                reason = 'Observation old or unknown'
        if reason: excluded.append((item, reason))
        else: eligible.append(item)
    return sorted(eligible, key=lambda x: x['price']), excluded
