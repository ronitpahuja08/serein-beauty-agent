"""Deterministic product catalogue helpers: product type, size, label-listed ingredients,
exact-variant matching and demo-offer ranking.

Nothing here asks a language model for facts. Every derived field is computed from the
community-contributed record text, so it inherits that record's errors and gaps.
An ingredient that is not found is reported as "not listed", never as "absent".
"""
from collections import Counter
import difflib
import re
import unicodedata

HAND_WASH = r'\bhand[\s-]*(?:wash(?:es|ing)?|soaps?|cleansers?)\b'

# Order matters: the first matching rule wins ("cream-to-foam cleanser" is a cleanser).
TYPE_RULES = [
    ('deodorant', r'deodor|d[ée]odorant|anti-?transpir|anti[- ]?perspirant|roll[- ]?on'),
    ('lip care', r'\blip\b|labial|baume[s]? [àa] l[èe]vres|lippen'),
    ('makeup', r'nail polish|vernis|\bgloss\b|lipstick|kajal|foundation|mascara|\b(?:bb|cc)[ -]*cream\b'),
    ('fragrance or powder', r'\btalc|powder|body spray|eau de|perfume'),
    ('hair care', r'conditioner|\bhair\b|scalp'),
    ('oral care', r'toothpaste|dentifrice|mouthwash'),
    ('wipes', r'\bwipes?\b|lingettes'),
    ('sunscreen', r'sunscreen|\bspf\b|sun protect|zonnebrand|solaire|in-sun|sun ?block|\bsun\b'),
    ('hand wash', HAND_WASH),
    ('hand cream', r'hand ?cream|handcreme|cr[èe]mes? (pour les )?mains|kremy do r|el & v'),
    ('foot cream', r'pieds|\bfoot\b'),
    ('body wash', r'body ?wash|shower|gels? douche|douchegel|\bbath\b|savons? liquides|liquid soap'),
    ('shampoo', r'shampoo|dandruff|anti-?pelliculaire'),
    ('exfoliator', r'scrub|exfoliat|\bpeel'),
    ('cleanser', r'cleans|face ?wash|facial ?wash|\bwash\b|reinig|limpiador|nettoyant|micellar|cleaner|foaming|facewash'),
    ('toner', r'toner|toning|tonique|t[ôo]nico'),
    ('serum', r'serum|s[ée]rum'),
    ('moisturiser', r'moistur|cream|cr[èe]me|creme|crema|lotion|hidrat|hydrat|baume|butter|gel cr|\bbalm'),
    ('suspension', r'\bsuspension\b'),
    ('serum', r'\bacid\b|retino|niacinamide|solution|peptide|ampoule|\boil\b|emulsion|\bgel\b'),
]

# Label-listed ingredients we look for (exact text patterns on the ingredient list).
ACTIVES = {
    'salicylic acid': r'salicylic acid|\bbha\b',
    'niacinamide': r'niacinamide',
    'ceramides': r'ceramide',
    'hyaluronic acid': r'hyaluronic acid|sodium hyaluronate|hyaluronate',
    'glycolic acid': r'glycolic acid',
    'lactic acid': r'lactic acid',
    'azelaic acid': r'azelaic acid',
    'retinoid': r'retinol|retinal\b|retinyl|hydroxypinacolone retinoate|retinoid',
    'benzoyl peroxide': r'benzoyl peroxide',
    'vitamin c': r'ascorbic acid|ascorbyl|ascorbate',
    'zinc oxide': r'zinc oxide',
    'titanium dioxide': r'titanium dioxide',
    'glycerin': r'glycerin|glycerol',
    'caffeine': r'caffeine',
    'tea tree': r'melaleuca|tea tree',
    'ketoconazole': r'ketoconazole',
    'coal tar': r'coal tar',
}
FRAGRANCE = r'\bparfum\b|\bfragrance\b|\bperfume\b|\baroma\b'

UNIT_ML = {'ml': 1, 'l': 1000, 'fl oz': 29.5735, 'floz': 29.5735, 'oz': None, 'g': None, 'kg': None}
STOP = {'the', 'a', 'an', 'and', 'for', 'of', 'with', 'in', 'product', 'show', 'find', 'me', 'tell', 'about', 'is',
        'what', 'price', 'prices', 'cost', 'compare', 'cheapest', 'buy', 'where', 'can', 'i', 'my', 'please', 'how',
        'much', 'does', 'do', 'it', 'to', 'on', 'any', 'have', 'you', 'ml', 'g', 'l', 'oz', 'offers', 'offer',
        'alternative', 'alternatives', 'instead', 'similar', 'cheaper', 'like', 'than', 'vs', 'or', 'which', 'one'}


def fold(text):
    """Lowercase and strip accents so 'Crème' matches 'creme'."""
    text = unicodedata.normalize('NFKD', text or '')
    return ''.join(c for c in text if not unicodedata.combining(c)).casefold()


def tokens(text):
    return re.findall(r'[a-z0-9]+', fold(text))


def parse_size(raw):
    """Return (amount, unit, ml_or_None). Unknown units stay unknown; no guessing."""
    s = fold(raw).replace(',', '.')
    m = re.search(r'(\d+(?:\.\d+)?)\s*(fl\.? ?oz|ml|l\b|oz|g\b|kg|gm)', s)
    if not m:
        return None, None, None
    amount = float(m.group(1)); unit = m.group(2).replace('.', '').replace(' ', '')
    unit = {'floz': 'fl oz', 'gm': 'g'}.get(unit, unit)
    factor = UNIT_ML.get(unit)
    return amount, unit, (round(amount * factor) if factor else None)


def size_label(p):
    amount, unit, _ = parse_size(p.get('size', ''))
    if amount is None:
        return 'size unknown'
    return f"{amount:g} {unit}"


def product_type(p):
    text = fold(p.get('name', '') + ' | ' + p.get('categories', ''))
    for label, pattern in TYPE_RULES:
        if re.search(pattern, text):
            return label
    return 'unclassified'


def listed_actives(p):
    text = fold(p.get('ingredients', ''))
    return [name for name, pattern in ACTIVES.items() if re.search(pattern, text)]


def fragrance_status(p):
    """'listed' when fragrance appears on the label text; otherwise 'not listed' (which is NOT proof of absence)."""
    text = fold(p.get('ingredients', ''))
    if not text.strip():
        return 'unknown (no ingredient text)'
    return 'listed' if re.search(FRAGRANCE, text) else 'not listed in record'


def quality_flags(p):
    flags = []
    if not p.get('size'):
        flags.append('size missing')
    cats = fold(p.get('categories', ''))
    if 'incorrect product type' in cats or re.search(r'milk-substitutes|baby-foods|plant-based-foods', cats):
        flags.append('category may be wrong')
    if len(p.get('ingredients', '')) < 30:
        flags.append('very short ingredient text')
    return flags


def brand_key(p):
    first = re.split(r'[,/]', p.get('brand', ''))[0]
    return ' '.join(tokens(first))


def canonical_brands(products):
    """Pick one spelling per brand for display: the most common form that is not all lower case
    ('CeraVe' rather than 'cerave' or 'Cerave' when contributors disagree)."""
    seen = {}
    for p in products:
        form = re.split(r'[,/]', p.get('brand', ''))[0].strip()
        if form:
            seen.setdefault(brand_key(p), Counter())[form] += 1
    def score(item):
        form, n = item
        return (not form.islower(), any(c.isupper() for c in form[1:]) and not form.isupper(), n)
    best = {k: max(c.items(), key=score)[0] for k, c in seen.items()}
    return {k: (v.title() if v.islower() else v) for k, v in best.items()}


def display_name(p, canon=None):
    raw = re.split(r'[,/]', p.get('brand', ''))[0].strip()
    brand = (canon or {}).get(brand_key(p), raw)
    name = (p.get('name') or '').strip()
    m = re.match(re.escape(raw), name, re.I) or re.match(re.escape(brand), name, re.I)
    rest = name[m.end():].strip() if m else name
    if rest[:1].islower():
        rest = rest[0].upper() + rest[1:]
    return f"{brand} {rest}".strip()


def enrich(products):
    # Medication references carry verified product facts for the walkthrough.
    # The shopping catalogue and its index use cosmetic label records only.
    products = [p for p in products if not p.get('reference_only')]
    out = []
    canon = canonical_brands(products)
    for p in products:
        q = dict(p)
        q['type'] = product_type(p)
        q['size_label'] = size_label(p)
        q['size_ml'] = parse_size(p.get('size', ''))[2]
        q['actives'] = listed_actives(p)
        q['fragrance'] = fragrance_status(p)
        q['flags'] = quality_flags(p)
        q['brand_key'] = brand_key(p)
        q['display'] = display_name(p, canon)
        q.setdefault('india_tagged', False)
        out.append(q)
    return out


def norm_brand(b):
    """'the derma co' and 'derma co' are the same brand."""
    return re.sub(r'^the ', '', b or '').strip().replace(' and ', ' ')


def known_brands(products):
    return {p['brand_key'] for p in products if p['brand_key']}


def _similar(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def detect_brand(query, products):
    """Return the catalogue brand mentioned in the query (normalised, without a leading 'the').
    Exact match first; otherwise a close spelling (e.g. 'cetaphill', 'mamearth') of a brand of 5+ letters.
    'simple' and 'plum' are ordinary words, so they count only when capitalised in the query."""
    toks = tokens(query)
    q = ' ' + ' '.join(toks).replace(' and ', ' ') + ' '
    brands = {norm_brand(b) for b in known_brands(products)} - {''}
    found = []
    for b in brands:
        if f' {b} ' not in q:
            continue
        if b in {'simple', 'plum'} and not re.search(r'\b' + b.capitalize() + r'\b', query):
            continue
        found.append(b)
    if found:
        return max(found, key=len)
    best, best_score = None, 0.0
    for b in brands:
        if b in {'simple', 'plum'} or len(b.replace(' ', '')) < 5:
            continue
        n = len(b.split())
        for i in range(len(toks) - n + 1):
            score = _similar(' '.join(toks[i:i + n]), b)
            if score >= 0.85 and score > best_score:
                best, best_score = b, score
    return best


def query_size_ml(query):
    _, _, ml = parse_size(query)
    return ml


GENERIC = {'cleanser', 'wash', 'face', 'facial', 'serum', 'cream', 'creme', 'lotion', 'moisturiser', 'moisturizer', 'moisturising',
           'moisturizing', 'gel', 'skin', 'sunscreen', 'spf', 'toner', 'shampoo', 'body', 'oil', 'daily', 'care', 'hand'}


def _term_hit(t, name_terms, joined):
    if t in name_terms or t in joined:
        return True
    return len(t) >= 5 and any(len(n) >= 4 and _similar(t, n) >= 0.84 for n in name_terms | joined)


def match_products(query, products, limit=12):
    """Score products by brand + name-token overlap, tolerating small spelling mistakes.
    Returns (rows, brand); each row is dict(score, product, full, exact_name)."""
    brand = detect_brand(query, products)
    q_terms = set(tokens(query)) - STOP
    if brand:
        q_terms -= set(brand.split()) | {'the'}
        q_terms = {t for t in q_terms if not any(_similar(t, w) >= 0.85 for w in brand.split() if len(w) >= 5)}
    q_terms = {t for t in q_terms if not re.fullmatch(r'\d+(ml|g|l|oz)?', t)}
    rows = []
    for p in products:
        if brand and norm_brand(p['brand_key']) != brand:
            continue
        name_list = [t for t in tokens(p['name']) if not re.fullmatch(r'\d+(ml|g|l|oz)?', t)]
        name_terms = set(name_list) - set(p['brand_key'].split()) - STOP
        joined = {a + b for a, b in zip(name_list, name_list[1:])} | {t.replace('-', '') for t in re.findall(r'[a-z]+-[a-z]+', fold(p['name']))}
        if not q_terms and brand:
            rows.append({'score': 0.1, 'product': p, 'full': False, 'exact_name': False}); continue
        hits = {t for t in q_terms if t in set(p['type'].split()) or _term_hit(t, name_terms, joined)}
        if not hits or (not brand and not (hits - GENERIC)):
            continue  # without a brand, generic words alone ("serum") are not a product match
        score = len(hits) / max(len(q_terms), 1) + 0.2 * len(hits) / max(len(name_terms), 1)
        rows.append({'score': score, 'product': p, 'full': hits == q_terms,
                     'exact_name': bool(name_terms) and all(any(n == t or _similar(n, t) >= 0.84 for t in q_terms) for n in name_terms)})
    rows.sort(key=lambda r: -r['score'])
    return rows[:limit], brand


def resolve_variant(query, products):
    """Exact-product lookup with clarification.

    Returns dict(status=..., product=..., candidates=[...]):
      'none'     -> no catalogue match
      'exact'    -> one product chosen (size given or only one variant)
      'clarify'  -> several plausible variants; ask the user
    """
    rows, brand = match_products(query, products, limit=40)
    if not rows:
        return {'status': 'none', 'brand': brand, 'candidates': []}
    full = [r for r in rows if r['full']]
    if full:
        exact = [r for r in full if r['exact_name']]
        top = [r['product'] for r in (exact or full)]
    else:
        best = rows[0]['score']
        top = [r['product'] for r in rows if r['score'] >= best - 0.05]
    want_ml = query_size_ml(query)
    if want_ml:
        sized = [p for p in top if p['size_ml'] == want_ml]
        if len(sized) == 1:
            return {'status': 'exact', 'product': sized[0], 'brand': brand, 'candidates': sized}
        if not sized:
            return {'status': 'clarify', 'brand': brand, 'candidates': top[:6], 'size_mismatch': want_ml}
        top = sized
    if len(top) == 1:
        return {'status': 'exact', 'product': top[0], 'brand': brand, 'candidates': top}
    return {'status': 'clarify', 'brand': brand, 'candidates': top[:6]}


def pick_from_candidates(reply, candidates):
    """Resolve a follow-up like '236 ml' or 'the second one' against earlier candidates."""
    ml = query_size_ml(reply)
    if ml:
        hit = [p for p in candidates if p['size_ml'] == ml]
        if len(hit) == 1:
            return hit[0]
    m = re.search(r'\b([1-6])\b|\b(first|second|third|fourth|fifth|sixth)\b', fold(reply))
    if m:
        idx = int(m.group(1)) - 1 if m.group(1) else ['first', 'second', 'third', 'fourth', 'fifth', 'sixth'].index(m.group(2))
        if 0 <= idx < len(candidates):
            return candidates[idx]
    terms = set(tokens(reply)) - STOP
    if terms:
        scored = sorted(((len(terms & set(tokens(p['name'] + ' ' + p['size']))), p) for p in candidates), key=lambda x: -x[0])
        if scored and scored[0][0] > 0 and (len(scored) == 1 or scored[0][0] > scored[1][0]):
            return scored[0][1]
    return None


def offers_for(product_id, offers):
    """Rank offers by known delivered total; offers with unknown delivery are listed separately."""
    rows = [o for o in offers if o['product_id'] == product_id]
    known = sorted([o for o in rows if o.get('delivery') is not None], key=lambda o: o['price'] + o['delivery'])
    unknown = [o for o in rows if o.get('delivery') is None]
    return known, unknown


def filter_products(products, ptype=None, require_actives=(), exclude_fragrance=False, india_only=False):
    out = []
    for p in products:
        if ptype and p['type'] != ptype:
            continue
        if any(a not in p['actives'] for a in require_actives):
            continue
        if exclude_fragrance and p['fragrance'] != 'not listed in record':
            continue
        if india_only and not p['india_tagged']:
            continue
        if 'category may be wrong' in p['flags']:
            continue
        out.append(p)
    return out


def alternatives(product, products, limit=5):
    """Same product type, ranked by shared label-listed actives. States differences; claims no equivalence."""
    out = []
    for c in products:
        if c['id'] == product['id'] or c['type'] != product['type'] or c['type'] == 'unclassified':
            continue
        if 'category may be wrong' in c['flags']:
            continue
        shared = sorted(set(product['actives']) & set(c['actives']))
        only_target = sorted(set(product['actives']) - set(c['actives']))
        only_alt = sorted(set(c['actives']) - set(product['actives']))
        score = len(shared) * 2 - len(only_target) + (0.5 if c['brand_key'] != product['brand_key'] else 0)
        out.append((score, c, shared, only_target, only_alt))
    out.sort(key=lambda x: -x[0])
    return [{'product': c, 'shared': s, 'missing': m, 'extra': e} for _, c, s, m, e in out[:limit]]
