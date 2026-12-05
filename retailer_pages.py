"""Find direct beauty product pages via TinyFish Search."""
import os
import re
import unicodedata
from urllib.parse import urlsplit, urlunsplit

import requests
from turn_metrics import call, submit

HOST_PATHS = {
    'nykaa.com': r'/[^/]+/p/\d+/?',
    'myntra.com': r'/[^?#]+/\d+/buy/?',
    'amazon.in': r'/(?:[^/]+/)?(?:dp|gp/product)/[A-Z0-9]{10}/?',
    'tirabeauty.com': r'/product/[^/]+/?',
    'plumgoodness.com': r'/products/[a-z0-9-]+/?',
    'beminimalist.co': r'/products/[a-z0-9-]+/?',
}
AMOUNTS = re.compile(r'\b(\d+(?:\.\d+)?)\s*(ml|g|gm|%)',re.I)
BUNDLE = re.compile(r'\b(?:bundle|combo|duo|pack of [2-9]|set of [2-9])\b',re.I)
STOP = {'buy','online','shop','india','the','for','new','york','by','pack','at','with','and','in'}


def product_page(url):
    if not isinstance(url,str) or len(url)>1000 or re.search(r'[\s)<>\\]',url):
        return None
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        if parsed.scheme!='https' or host is None or parsed.netloc!=host:
            return None
        rule = HOST_PATHS.get(host.removeprefix('www.'))
        if not rule or not re.fullmatch(rule,parsed.path,re.I):
            return None
        # Keep only explicit variant selectors, not tracking parameters.
        variants = [pair for pair in parsed.query.split('&') if re.fullmatch(r'(?:variant|skuId)=\d+',pair)]
        return urlunsplit(('https',host,parsed.path,'&'.join(variants),''))
    except ValueError:
        return None


def title_words(text):
    text = ''.join(c for c in unicodedata.normalize('NFKD',text.lower()) if not unicodedata.combining(c))
    text = re.sub(r'moisturis', 'moisturiz', text)
    return set(re.findall(r'[a-z0-9]+',text))-STOP


def page_identity(url):
    parsed = urlsplit(url)
    return parsed.hostname.removeprefix('www.'), parsed.path.rstrip('/').lower()


def same_product(query, title):
    left, right = title_words(query),title_words(title)
    if len(left)<2 or not left <= right:
        return False
    sizes = lambda s: {(v.lower(),'g' if u.lower()=='gm' else u.lower()) for v,u in AMOUNTS.findall(s)}
    required = sizes(query)
    units = {unit for _,unit in required}
    if required != {(value,unit) for value,unit in sizes(title) if unit in units}:
        return False
    if BUNDLE.search(title) and not BUNDLE.search(query):
        return False
    for finish in ('matte','glossy','satin','shimmer','waterproof','tinted'):
        if finish in right and finish not in left and len(left) > 3:
            return False
    return True


def search_pages(query, *, exact=False):
    key = os.getenv('TINYFISH_API_KEY','').strip()
    if not key or not 3<=len(query)<=160:
        return []
    sites = ' OR '.join('site:'+name for name in ('nykaa.com','tirabeauty.com','myntra.com','amazon.in'))
    try:
        response=call(requests.get, 'https://api.search.tinyfish.ai',params={'query':f'{query} ({sites})'},
                              headers={'X-API-Key':key},timeout=8)
        response.raise_for_status()
        data=response.json()
    except (requests.RequestException,ValueError):
        return []
    results = data.get('results',[]) if isinstance(data,dict) else []
    found={}
    for row in results if isinstance(results,list) else []:
        if not isinstance(row,dict):
            continue
        url=product_page(row.get('url'))
        title=row.get('title')
        if not url or not isinstance(title,str) or (exact and not same_product(query,title)):
            continue
        if exact and BUNDLE.search(urlsplit(url).path) and not BUNDLE.search(query):
            continue
        title=re.sub(r'[\[\]<>\r\n]', ' ', title).strip()[:160]
        if title:
            identity = (page_identity(url),urlsplit(url).query) if exact else page_identity(url)
            found.setdefault(identity,{'url':url,'title':title,'store':urlsplit(url).hostname.removeprefix('www.')})
    return list(found.values())[:6]
