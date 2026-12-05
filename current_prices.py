"""Read-only, no-key PriceInIndia search; results are not checkout quotes."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import math
import requests
from price_sources import PriceSourceError, _https_url

ENDPOINT = 'https://mcp.priceinindia.website/mcp'

def search_current_prices(query):
    query = query.strip()
    if not 2 <= len(query) <= 200:
        raise PriceSourceError('Enter a product query between 2 and 200 characters.')
    payload = {'jsonrpc':'2.0','id':1,'method':'tools/call',
               'params':{'name':'search_products','arguments':{'query':query,'per_page':20}}}
    try:
        response = requests.post(ENDPOINT, json=payload, headers={'Accept':'application/json, text/event-stream'}, timeout=25)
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
        rows.append({'title':str(item.get('title') or 'Unnamed listing'), 'store':str(item.get('store') or 'Unknown'),
                     'price':price, 'currency':item.get('currency'), 'observed_at':observed, 'age_hours':age,
                     'in_stock':not stock if type(stock) is bool else None, 'url':_https_url(item.get('productUrl')),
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
