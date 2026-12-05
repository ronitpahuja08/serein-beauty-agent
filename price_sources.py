"""Rewalto commerce-data adapter. Dated observations are not live checkout quotes."""
from datetime import datetime, timezone
from urllib.parse import urlparse
import re
import requests

BASE='https://api.rewalto.com'
ALLOWED_RETAILERS={'nykaa','myntra','amazon_in','flipkart','bigbasket','blinkit','zepto','instamart','tata_1mg','pharmeasy','netmeds','jiomart'}

class PriceSourceError(Exception): pass

def _https_url(value):
    if not isinstance(value,str): return None
    p=urlparse(value)
    return value if p.scheme=='https' and p.netloc and not p.username and not p.password else None

def normalize_listing(item):
    """Preserve uncertainty; never merge variants or default missing prices to zero."""
    if not isinstance(item,dict): return None
    latest=item.get('latest') if isinstance(item.get('latest'),dict) else {}
    minor=latest.get('priceMinor'); minor = minor if type(minor) is int and minor>=0 else None
    stamp=latest.get('observedAt'); age=None
    if isinstance(stamp,str):
        try:
            parsed=datetime.fromisoformat(stamp.replace('Z','+00:00'))
            if parsed.tzinfo is not None:
                delta=(datetime.now(timezone.utc)-parsed).total_seconds()/3600
                if delta >= -0.0833: age=max(0,delta)
        except (ValueError,OverflowError): pass
    return {'listing_id':item.get('id'), 'retailer':item.get('retailer') or 'unknown', 'title':item.get('title') or 'Unnamed listing',
            'brand':item.get('brand'), 'pack':item.get('packSizeRaw'), 'product_id':item.get('productId'),
            'price_minor':minor, 'currency':latest.get('currency'), 'in_stock':latest.get('inStock') if type(latest.get('inStock')) is bool else None,
            'pincode':latest.get('pincode'), 'observed_at':stamp, 'age_hours':age, 'stale':age is None or age>48,
            'url':_https_url(item.get('url')), 'source':'Rewalto', 'shipping':None}

def sample_listings():
    try:
        r=requests.get(BASE+'/v1/data/samples',params={'dataset':'listings'},timeout=20);r.raise_for_status();body=r.json()
    except (requests.RequestException,ValueError) as exc: raise PriceSourceError('Sample data could not be retrieved. Please try again later.') from exc
    data=body.get('data') if isinstance(body,dict) else None
    if not isinstance(data,list): raise PriceSourceError('The provider returned an unexpected sample response.')
    rows=[]
    for group in data:
        if isinstance(group,dict) and isinstance(group.get('rows'),list):
            rows.extend(filter(None,(normalize_listing(x) for x in group['rows'])))
    return rows

def search_listings(query,key,retailer=None,pincode=None):
    query=query.strip()
    if not 1<=len(query)<=200: raise PriceSourceError('Enter a product query between 1 and 200 characters.')
    if not key: raise PriceSourceError('A Rewalto key is required for current searches.')
    if retailer and retailer not in ALLOWED_RETAILERS: raise PriceSourceError('Unsupported retailer.')
    if pincode and not re.fullmatch(r'[1-9]\d{5}',pincode): raise PriceSourceError('Enter a valid six-digit Indian PIN code.')
    params={'q':query,'include':'latest','limit':10}
    if retailer:params['retailer']=retailer
    if pincode:params['pincode']=pincode
    try: r=requests.get(BASE+'/v1/data/listings/search',params=params,headers={'Authorization':'Bearer '+key},timeout=25)
    except requests.RequestException as exc: raise PriceSourceError('Could not reach Rewalto. No prices were retrieved.') from exc
    if r.status_code in (401,403): raise PriceSourceError('The provider rejected the key or access permissions.')
    if r.status_code==402: raise PriceSourceError('The provider reports no available credits or a plan restriction.')
    if r.status_code==429: raise PriceSourceError('The provider rate limit was reached. Try again later.')
    if not r.ok: raise PriceSourceError(f'The provider returned HTTP {r.status_code}; no prices were retrieved.')
    try: body=r.json()
    except ValueError as exc: raise PriceSourceError('The provider returned unreadable data.') from exc
    data=body.get('data') if isinstance(body,dict) else None
    if not isinstance(data,list): raise PriceSourceError('The provider returned an unexpected listing response.')
    rows=[x for x in (normalize_listing(item) for item in data) if x]
    return rows,body.get('meta',{})
