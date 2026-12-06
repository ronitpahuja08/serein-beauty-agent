"""Compare variant evidence before comparing money. Missing data is never a match."""
import re
from decimal import Decimal, InvalidOperation
from itertools import combinations
from current_prices import compare_selected
from retailer_pages import product_page, title_words

SIZE = re.compile(r'(?<![\d.])(\d+(?:\.\d+)?)\s*(ml|litres?|l|kg|gm|grams?|g)\b')
STRENGTH = re.compile(r'(\d+(?:\.\d+)?)\s*%')
PACK_COUNT = re.compile(
    r'\b(?:pack of|set of|pack)\s*(\d+)|\b(\d+)\s*[x×]\s*(?=\d)'
    r'|(?:(?<=ml)|(?<=g))\s*[x×]\s*(\d+)|\b(\d+)\s*(?:pcs|packs?)\b'
)
KIT = re.compile(r'\b(?:bundle|combo|kit|duo|set|gift|refill)\b|\b(?:wash|serum|cream|cleanser|lotion|shampoo|toner|gel|mask|sunscreen|oil)\b.*?(?:\s[+&]\s|\band\b).*?\b(?:lotion|serum|cream|wash|cleanser|conditioner|shampoo|mask|balm|toner|oil|sunscreen)\b')
COLOUR = re.compile(r'\b(?:pink|red|brown|nude|berry|mauve|black|beige|coral|peach|rose|plum|ivory|tan)\b')
SHADE = re.compile(r'\b(?:lipstick|foundation|concealer|lip liner|blush|lip gloss|shade)\b')


def product_words(title):
    """Name and formula terms, independent of measured quantities and pack count."""
    title = PACK_COUNT.sub(' ', title.casefold())
    return title_words(STRENGTH.sub(' ', SIZE.sub(' ', title)))


def fields(item):
    title = re.sub(r'\s+', ' ', item.get('title','').casefold()).strip()
    def size(m):
        v,u=m.groups()
        return str((Decimal(v)*(1000 if u in ('l','litre','litres','kg') else 1)).normalize())+('ml' if u.startswith(('l','ml')) else 'g')
    sizes = {size(m) for m in SIZE.finditer(title)}
    strength = {Decimal(x) for x in STRENGTH.findall(title)}
    count = PACK_COUNT.search(title)
    shade = re.findall(r'\bshade\s*[:#-]?\s*([\w-]+)',title)
    shade += COLOUR.findall(title) if SHADE.search(title) else []
    if SHADE.search(title):
        shade += re.findall(r'\b\d{2,4}\b',SIZE.sub(' ',title))
    name = re.sub(r'\b(?:online|buy|shop|india|by|at|for)\b',' ',SIZE.sub(' ',title))
    words = tuple(sorted(re.findall(r'[a-z0-9]+',name)))
    return dict(size=sizes,strength=strength,shade=set(shade),name=words,
                count=int(next(x for x in count.groups() if x)) if count else 1,
                kit=bool(KIT.search(title)),needs_shade=bool(SHADE.search(title)))


def identity(items):
    fs = [fields(x) for x in items]
    unknown = {key for item in items for key in item.get("missing_requested_fields", [])}
    for i,j in combinations(range(len(items)),2):
        a,b=items[i],items[j]
        x,y=fs[i],fs[j]
        for k in ('size','shade','strength','count','kit'):
            if x[k]!=y[k] and (k in ('count','kit') or (x[k] and y[k])):
                return 'conflict',k
        if any(len(z['size'])>1 for z in (x,y)):
            return 'conflict','size'
        if a.get('barcode') and b.get('barcode'):
            if a['barcode']!=b['barcode']:
                return 'conflict','barcode'
            if re.fullmatch(r'\d{8,14}',str(a['barcode'])):
                continue
        if a.get('store') and a['store']!='Unknown' and a['store']==b.get('store') and a.get('sku') and b.get('sku'):
            if a['sku']!=b['sku']:
                return 'conflict','SKU'
            continue
        if x['name']!=y['name'] or len(x['name'])<2:
            return 'conflict','product or formula'
        if x['kit'] or x['count']>1:
            unknown.add('pack contents')
        if not x['size'] or not y['size']:
            unknown.add('size')
        if x['needs_shade'] and not (x['shade'] and y['shade']):
            unknown.add('shade')
        if any(w in x['name'] for w in ('serum','retinol','acid')) and not (x['strength'] and y['strength']):
            unknown.add('strength')
    return ('unknown',', '.join(sorted(unknown))) if unknown else ('match','')


def compare_reply(message, listings):
    m=re.fullmatch(r'(compare|confirm)\s+(all|\d+(?:\s*(?:and|,|&)\s*\d+)+)[.!]?',message,re.I)
    if not m:
        return None
    ids=list(range(1,len(listings)+1)) if m[2].lower()=='all' else [int(i) for i in re.findall(r'\d+',m[2])]
    if len(set(ids))<2 or len(ids)!=len(set(ids)) or min(ids)<1 or max(ids)>len(listings):
        return 'Choose different listing numbers from the latest search.'
    items=[listings[i-1] for i in ids]
    status,why=identity(items)
    if status=='conflict':
        return f'These listings show different {why} details. Choose one matching variant and pack.'
    if status=='unknown' and m[1].lower()!='confirm':
        return f'Please check the {why}, shade, strength and pack count on each page. Only if identical, reply **confirm '+ ' and '.join(map(str,ids))+'**.'
    ranked,excluded=compare_selected(items)
    lines=['User-confirmed variant · item prices' if status=='unknown' else 'Matching variant · item prices']
    if len(ranked)<2:
        lines=['Fewer than two eligible offers. No price comparison available.']
    else:
        for row in ranked:
            url=product_page(row.get('direct_url') or row.get('url'))
            fee=row.get('delivery')
            try:
                fee=Decimal(str(fee))
            except InvalidOperation:
                fee=None
            total=f"₹{row['price']+fee:.2f} delivered" if fee is not None and fee.is_finite() and fee>=0 else 'delivery unknown'
            link=f'[Product page]({url})' if url else 'direct link unavailable'
            lines.append(f"- {row['store']} · ₹{row['price']:.2f} · {total} · in stock at {row['observed_at']} · {link}")
    lines.extend(f"Excluded {row['store']} — {reason}" for row,reason in excluded)
    return '\n'.join(lines+['Check final stock and fees at checkout.'])
