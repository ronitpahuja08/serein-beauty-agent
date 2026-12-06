"""Conversation router: decides which tool answers a message.

Routing is an explicit, deterministic decision layer (plan section 5):
  safety -> pending clarification -> offers/price -> alternatives -> "does X contain Y"
  -> guided discovery (stated concern) -> exact product lookup -> general RAG.

Product facts, sizes and offers come from structured data, never from the language model.
The language model only writes the educational part, from retrieved passages, with citations.
"""
import re
from shopping_rules import PRIVATE

import catalog
from backend import retrieve, generate, safety_reply, ingredient_check
from online_products import search_products as search_online_products, ProductLookupError
from current_prices import search_current_prices
from price_sources import PriceSourceError
from retailer_pages import product_page, search_pages

PRICE_RE = re.compile(r'\b(price|prices|cost|costs|cheapest|cheaper|compare prices|offers?|deals?|buy|purchase|budget|rupees?|rs\.?|inr|in stock|availability|available)\b|₹|\b(under|below|less than)\s*(rs\.?\s*)?\d', re.I)
ALT_RE = re.compile(r'\b(alternatives?|instead of|similar to|substitutes?|dupes?|replacement|swap|out of stock|unavailable|cheaper than)\b', re.I)
CONTAINS_RE = re.compile(r'\b(contain|contains|containing|include|includes|fragrance[- ]free|perfume[- ]free|have|has)\b', re.I)
BUDGET_RE = re.compile(r'(?:under|below|less than|within|budget(?: of)?|upto|up to)\s*(?:₹|rs\.?|inr)?\s*(\d{2,5})', re.I)

CONCERNS = {
    'acne': {'words': r'acne|pimples?|breakouts?|blackheads?|whiteheads?|(?<!dark )\bspots\b|zits?|clogged pores',
             'guides': ['guide-acne-nhs', 'guide-acne-treatment-aad'],
             'actives': ['salicylic acid', 'benzoyl peroxide', 'retinoid'],
             'why': 'the NHS acne page names salicylic acid and benzoyl peroxide as over-the-counter options, and the AAD page describes retinoids such as adapalene'},
    'oily': {'words': r'oily|greasy|shiny|shine|excess oil',
             'guides': ['guide-oily-skin-aad'], 'actives': ['salicylic acid', 'glycolic acid', 'lactic acid'],
             'why': 'the AAD oily-skin page says salicylic, glycolic and lactic acids can reduce oiliness but may be too harsh for some people'},
    'dry': {'words': r'\bdry\b|flaky|dehydrated|tight skin',
            'guides': ['guide-dry-skin-relief-aad'], 'actives': ['glycerin', 'hyaluronic acid', 'ceramides'],
            'avoid_fragrance': True,
            'why': 'the AAD dry-skin page recommends fragrance-free products and lists glycerin and hyaluronic acid among helpful ingredients'},
    'sensitive': {'words': r'sensitive|irritat|stinging|burning|reactive',
                  'guides': ['guide-sensitive-skin-dermnet', 'guide-sensitive'], 'actives': [], 'avoid_fragrance': True,
                  'why': 'DermNet and the AAD both recommend fragrance-free products for sensitive skin'},
    'sun': {'words': r'sunscreen|\bspf\b|sun ?protection|sunburn|tanning|\bsun\b',
            'guides': ['guide-sunscreen-selection-aad'], 'actives': [], 'type': 'sunscreen',
            'why': 'the AAD advises checking the label for broad spectrum, SPF 30 or higher and water resistance'},
    'darkspots': {'words': r'dark spots?|pigment|acne marks|uneven (skin )?tone|blemish marks',
                  'guides': ['guide-dark-spots-darker-skin-aad'], 'actives': ['azelaic acid', 'glycolic acid', 'vitamin c', 'retinoid'],
                  'why': 'the AAD dark-spots page names azelaic acid, glycolic acid, kojic acid, vitamin C and retinoids as over-the-counter options'},
    'dandruff': {'words': r'dandruff|flaky scalp|scalp flakes',
                 'guides': ['guide-dandruff-nhs'], 'actives': ['salicylic acid', 'ketoconazole', 'coal tar'], 'type': 'shampoo',
                 'why': 'the NHS dandruff page suggests shampoos containing ketoconazole, coal tar or salicylic acid'},
    'eczema': {'words': r'eczema|atopic',
               'guides': ['guide-atopic-eczema-nhs'], 'actives': [], 'type': 'moisturiser', 'avoid_fragrance': True,
               'why': 'the NHS describes emollients as a main part of eczema care (these products are not a substitute for that advice)'},
    'rosacea': {'words': r'rosacea|facial redness|flushing',
                'guides': ['guide-rosacea-nhs'], 'actives': [], 'type': 'sunscreen',
                'why': 'the NHS rosacea page suggests daily SPF 30 sunscreen and gentle skincare'},
}

TYPE_WORDS = [('exfoliator', r'exfoliat\w*|\b(?:face|facial) scrub\b'), ('cleanser', r'cleanser|face ?wash|facewash|\bwash\b'), ('moisturiser', r'moisturi[sz]er|\bcream\b|lotion|emollient'),
              ('sunscreen', r'sunscreen|\bspf\b|sunblock'), ('serum', r'serum'), ('toner', r'toner'), ('shampoo', r'shampoo')]

MAX_PRODUCTS = 5


def detect_concerns(q):
    return [k for k, c in CONCERNS.items() if re.search(c['words'], q, re.I)]


def detect_type(q):
    for t, pattern in TYPE_WORDS:
        if re.search(pattern, q, re.I):
            return t
    return None


def budget_of(q):
    m = BUDGET_RE.search(q)
    return int(m.group(1)) if m else None


def strip_commerce(q):
    """Remove budget/price wording before asking the educational model."""
    q = re.sub(r'(?:under|below|less than|within|budget(?: of)?|upto|up to)\s*(?:₹|rs\.?|inr)?\s*\d+\s*(?:rupees|rs|inr)?', '', q, flags=re.I)
    return re.sub(r'\b(price|prices|cost|cheapest|cheaper|buy|budget)\b', '', q, flags=re.I).strip()


def product_source(p):
    return {'title': f"{p['display']} · {p['size_label']} (product record)", 'url': p['source_url'],
            'text': f"Type: {p['type']}. Size: {p['size_label']}. Label-listed actives found: {', '.join(p['actives']) or 'none of those we check'}. "
                    f"Fragrance: {p['fragrance']}. Ingredients as recorded: {p['ingredients'][:300]}", 'kind': 'product', 'id': p['id']}


def describe(p, n):
    actives = ', '.join(p['actives']) if p['actives'] else 'none of the ingredients we check for'
    india = ' · tagged as sold in India by a contributor' if p.get('india_tagged') else ''
    flags = f" · data caveat: {', '.join(p['flags'])}" if p['flags'] else ''
    return (f"- **{p['display']}** ({p['size_label']}, {p['type']}) [{n}]  \n"
            f"  Label lists: {actives}. Fragrance: {p['fragrance']}{india}{flags}")


def clarify(candidates, intent, original, note=''):
    lines = [note] if note else []
    lines.append('I found more than one matching product variant. Which one do you mean? Reply with the size or the number.')
    for i, p in enumerate(candidates, 1):
        lines.append(f"{i}. {p['display']} — {p['size_label']}")
    lines.append('\nI only compare offers for one exact variant, so I will not mix sizes.')
    return {'text': '\n'.join(lines), 'sources': [product_source(p) for p in candidates], 'intent': 'clarify',
            'pending': {'intent': intent, 'ids': [p['id'] for p in candidates], 'query': original}}


# ----- handlers -----------------------------------------------------------------------------

def handle_offers(query, product, ctx):
    known, unknown = catalog.offers_for(product['id'], ctx['offers'])
    src = [product_source(product)]
    head = f"**{product['display']} · {product['size_label']}** [1]\n\n"
    if not known and not unknown:
        text = (head + 'I have no recorded offers for this exact variant, so I cannot compare prices or say which store is cheapest. '
                'You can check the store search links in the Product library, then enter the prices you see on the Compare offers page.')
        return {'text': text, 'sources': src, 'intent': 'offers'}
    rows = []
    for o in known:
        rows.append({'Store': o['seller'], 'Item (₹)': o['price'], 'Delivery (₹)': o['delivery'], 'Delivered total (₹)': o['price'] + o['delivery'],
                     'Stock': o['stock'], 'As of': o.get('as_of', 'unknown'), 'Data': 'DEMO — fictional'})
    for o in unknown:
        rows.append({'Store': o['seller'], 'Item (₹)': o['price'], 'Delivery (₹)': 'unknown', 'Delivered total (₹)': 'unknown',
                     'Stock': o['stock'], 'As of': o.get('as_of', 'unknown'), 'Data': 'DEMO — fictional'})
    text = head + '⚠️ **Demo data only.** These store names and prices are fictional examples, not live offers.\n\n'
    if known:
        best = known[0]
        text += f"Ordered by delivered total (item + delivery) where delivery is known. Among the demo offers with known delivery, the lowest total is **{best['seller']}** at ₹{best['price'] + best['delivery']}."
    if unknown:
        text += f"\n\n{len(unknown)} offer(s) have an unknown delivery fee, so they are listed separately and cannot be called cheapest."
    budget = budget_of(query)
    if budget and known:
        within = [o for o in known if o['price'] + o['delivery'] <= budget]
        text += f"\n\nWithin your ₹{budget} budget (demo data): {', '.join(o['seller'] for o in within) or 'none of the offers with a known total'}."
    return {'text': text, 'sources': src, 'table': rows, 'intent': 'offers'}


def handle_alternatives(query, product, ctx):
    alts = ctx.get('alternatives')
    if alts is None:
        alts = catalog.alternatives(product, ctx['products'])
    src = [product_source(product)]
    if not alts:
        return {'text': f"I could not find another **{product['type']}** in this library to suggest instead of {product['display']} [1].",
                'sources': src, 'intent': 'alternatives'}
    lines = [f"Other **{product['type']}** records in this library, compared with **{product['display']} ({product['size_label']})** [1]. "
             'These are not proven equivalents: formulas, concentrations and sizes differ, and labels may be incomplete.\n']
    for i, a in enumerate(alts, 2):
        p = a['product']; src.append(product_source(p))
        diff = []
        diff.append(f"shared label-listed actives: {', '.join(a['shared']) or 'none of those we check'}")
        if a['missing']:
            diff.append(f"does not list: {', '.join(a['missing'])}")
        if a['extra']:
            diff.append(f"additionally lists: {', '.join(a['extra'])}")
        diff.append(f"size {p['size_label']}")
        diff.append(f"fragrance {p['fragrance']}")
        lines.append(f"- **{p['display']}** [{i}] — " + '; '.join(diff))
        offer = ctx.get('availability', {}).get(p['id'])
        if offer:
            url = offer['verified_url']
            lines.append(f"  [Retailer listing]({url}) · ₹{offer['price']:.2f} before delivery")
        elif 'availability' in ctx:
            lines.append("  Price and current stock were not verified for this exact pack.")
    if 'availability' not in ctx:
        lines.append('\nNo verified prices are connected, so I cannot say which is cheaper.')
    return {'text': '\n'.join(lines), 'sources': src, 'intent': 'alternatives'}


def handle_contains(query, product, ctx):
    q = catalog.fold(query)
    src = [product_source(product)]
    head = f"**{product['display']} · {product['size_label']}** [1]: "
    if re.search(r'fragrance|perfume|parfum|scent', q):
        status = product['fragrance']
        if status == 'listed':
            msg = 'fragrance (parfum/fragrance) **appears** in the recorded ingredient list.'
        elif status.startswith('unknown'):
            msg = 'there is no ingredient text in this record, so I cannot tell.'
        else:
            msg = ('fragrance/parfum was **not found** in the recorded ingredient list. That is not proof the product is fragrance-free: '
                   'the record may be incomplete or out of date, and other scent ingredients may use different names. Check the current pack.')
        return {'text': head + msg, 'sources': src, 'intent': 'contains'}
    m = re.search(r'(?:contain|contains|containing|include|includes|have|has|with)\s+(?:any\s+)?([a-z][a-z0-9 \-]{2,40}?)(?:\?|$|\.|,| or | and )', q)
    if not m:
        return {'text': head + 'which ingredient should I look for? For example: "Does it contain niacinamide?"', 'sources': src, 'intent': 'contains'}
    ingredient = m.group(1).strip()
    for name, pattern in catalog.ACTIVES.items():  # accept synonyms we know about
        if re.search(pattern, ingredient):
            hit = name in product['actives']
            msg = (f"**{name}** appears in the recorded ingredient list." if hit else
                   f"**{name}** was not found in the recorded ingredient list. This does not prove it is absent; the record may be incomplete.")
            return {'text': head + msg + ' A text match says nothing about concentration or suitability.', 'sources': src, 'intent': 'contains'}
    return {'text': head + ingredient_check(product['ingredients'], ingredient), 'sources': src, 'intent': 'contains'}


def discovery_evidence(concerns, docs):
    """Passages of every guidance page mapped to the concerns, taken round-robin so each concern
    gets at least its first passage; at most 4."""
    guide_ids = []
    for c in concerns:
        guide_ids += [g for g in CONCERNS[c]['guides'] if g not in guide_ids]
    by_guide = {}
    for d in docs:
        if d['kind'] == 'guidance':
            by_guide.setdefault(d['id'].rsplit('-', 1)[0], []).append(d)
    lists = [by_guide.get(g, []) for g in guide_ids]
    return [lst[i] for i in range(max(map(len, lists), default=0)) for lst in lists if i < len(lst)][:4]


def handle_discovery(query, concerns, ctx):
    ptype = detect_type(query)
    budget = budget_of(query)
    evidence = ctx.get('discovery_sources') or discovery_evidence(concerns, ctx['docs'])
    edu = generate(strip_commerce(query) or query, evidence, ctx.get('provider', 'Quick source summary'), ctx.get('history'), ctx.get('gemini_key')) if evidence else ''
    # product step: deterministic filters derived from the cited guidance
    main = concerns[0]; spec = CONCERNS[main]
    ptype = ptype or spec.get('type')
    avoid_fragrance = any(CONCERNS[c].get('avoid_fragrance') for c in concerns)
    pool = catalog.filter_products(ctx['products'], ptype=ptype, exclude_fragrance=avoid_fragrance)
    if avoid_fragrance:
        # A marketing blurb or a short ingredient claim cannot support this filter.
        pool = [p for p in pool if len(re.split(r'[,;]',p['ingredients'])) >= 5 and '?' not in p['ingredients']
                and 'retinoid' not in p['actives']]
    if 'sensitive' in concerns:
        exfoliants = {'salicylic acid','glycolic acid','lactic acid'}
        pool = [p for p in pool if not set(p['actives']) & exfoliants]
    if ptype == 'serum':
        pool = [p for p in pool if re.search(r'\bserums?\b',catalog.fold(p['name']))]
    if ptype == 'exfoliator':
        pool = [p for p in pool if p['brand'] != 'Unknown'
                and re.search(r'\b(?:facial|face|cleanser)\b',p['name'],re.I)
                and not re.search(r'\b(?:body|feet|foot|socks?|scalp|hands?|hair)\b',p['name'],re.I)
                and ('acne' not in concerns or not re.search(r'\bscrub\b',p['name'],re.I))]
    wanted = [a for c in concerns for a in CONCERNS[c]['actives']]
    limit = ctx.get('max_products', MAX_PRODUCTS)
    if wanted:
        primary = set(CONCERNS[concerns[0]]['actives'])  # the first-mentioned concern counts double
        topical_match = r'\b(?:oily|oil[- ]control|oil[- ]free|blemish(?:es)?|non[- ]?comedogenic)\b'
        ranked = sorted((p for p in pool if set(p['actives']) & set(wanted)),
                        key=lambda p: ('oily' in concerns and ptype == 'cleanser' and not re.search(topical_match,p['name'],re.I),
                                       -(2 * len(set(p['actives']) & primary) + len(set(p['actives']) & set(wanted))),
                                       bool(p['flags']), not p.get('india_tagged')))
    else:
        moisturising_ingredients = {'glycerin','hyaluronic acid','ceramides'}
        ranked = sorted(pool, key=lambda p: (
            -len(set(p['actives']) & moisturising_ingredients) if avoid_fragrance else 0,
            not p.get('india_tagged'), bool(p['flags'])))
    select_products = ctx.get('select_products')
    picks = select_products(ranked,limit) if select_products else ranked[:limit]
    sources = list(evidence)
    parts = [edu] if edu else []
    if not ptype:
        parts.append('\n**To narrow products down:** which product type are you shopping for (cleanser, moisturiser, sunscreen, serum)? '
                     'Any preferences such as fragrance-free or a budget?')
    if picks and ctx.get('lead_pick'):
        p = picks[0]
        sources.append(product_source(p))
        match = [active for active in p['actives'] if active in wanted]
        detail = f"The recorded label lists {', '.join(match)}" if match else 'The recorded label matches the product type and filters'
        parts.insert(0, f"**First option to consider: {p['display']} ({p['size_label']})**\n"
                        f"{detail} [{len(sources)}]. Check the current pack before buying.\n")
    elif picks:
        criteria = []
        if ptype: criteria.append(f'type = {ptype}')
        if wanted: criteria.append(f"label lists at least one of: {', '.join(dict.fromkeys(wanted))}")
        if avoid_fragrance: criteria.append('no fragrance/parfum found in the recorded ingredients')
        parts.append(f"\n**Sourced product records that match those filters** ({'; '.join(criteria) or 'general'}). "
                     f"Why these filters: {spec['why']}.")
        for p in picks:
            sources.append(product_source(p)); parts.append(describe(p, len(sources)))
        parts.append('\nThis is a label-based shortlist, not a personal recommendation or diagnosis. Records are community-contributed; '
                     'check the current pack, and patch-test new products.')
    elif ptype:
        parts.append(f"\nI couldn’t verify a {ptype} that meets those ingredient-label filters.")
    if budget:
        parts.append(f"\nYou mentioned a ₹{budget} budget. I have no verified live prices, so I cannot check budget fit. "
                     'Use the store links in the Product library and compare what you find on the Compare offers page.')
    if any(c in ('eczema', 'rosacea') for c in concerns) or re.search(r'severe|painful|scarring|bleeding|infect', query, re.I):
        parts.append('\nFor severe, painful, spreading or persistent symptoms, please see a pharmacist, GP or dermatologist.')
    return {'text': '\n'.join(parts).strip(), 'sources': sources, 'intent': 'discovery'}


def handle_product(query, product, ctx):
    p = product
    src = [product_source(p)]
    india = 'Yes (contributor tag, not verified availability)' if p.get('india_tagged') else 'Not tagged'
    text = (f"**{p['display']}** [1]\n\n"
            f"- Size: {p['size_label']}\n- Product type (derived from the record): {p['type']}\n"
            f"- Label-listed actives we check for: {', '.join(p['actives']) or 'none found'}\n"
            f"- Fragrance: {p['fragrance']}\n- Tagged as sold in India: {india}\n")
    if p['flags']:
        text += f"- Data caveats: {', '.join(p['flags'])}\n"
    text += ('\nThis is community-contributed label information from Open Beauty Facts and may not match the pack sold today. '
             'Ask me "compare prices", "alternatives" or "does it contain …" about this product.')
    return {'text': text, 'sources': src, 'intent': 'product', 'focus': p['id']}


def handle_rag(query, ctx):
    # Educational questions prefer guidance passages; questions naming a brand prefer product records.
    prefer = 'product' if catalog.detect_brand(query, ctx['products']) else 'guidance'
    evidence = retrieve(query, ctx['docs'], ctx['vectors'], prefer=prefer)
    answer = generate(query, evidence, ctx.get('provider', 'Quick source summary'), ctx.get('history'), ctx.get('gemini_key'))
    return {'text': answer, 'sources': evidence, 'intent': 'rag'}

def online_lookup_query(query):
    """Only send explicit product searches; never intentionally send skin-history text."""
    if PRIVATE.search(query) or re.search(r'\b(?:breastfeed\w*|pain|prescription)\b', query, re.I):
        return None
    if detect_concerns(query): return None
    q = re.sub(r'^(?:please\s+)?(?:find|search(?:\s+for)?|look\s+up|show\s+me|tell\s+me\s+about)\s+', '', query.strip(), flags=re.I)
    if q == query.strip(): return None
    explicit = bool(re.match(r'^(?:product|item)\s+', q, re.I))
    q = re.sub(r'^(?:product|item)\s+', '', q, flags=re.I).strip(' .?!')
    looks_like_product = bool(re.search(r'\b(cleanser|face\s?wash|serum|moisturi[sz]er|sunscreen|shampoo|lotion|lipstick|cream|toner|conditioner|gel|product)\b',q,re.I))
    return q if (explicit or looks_like_product) and 3 <= len(q) <= 160 else None

def handle_online_product(query):
    """Return separate sourced candidate records; never assume variants are equal."""
    errors=[]
    try: products=search_online_products(query)
    except ProductLookupError: products=[];errors.append('Product-label database unavailable')
    try: listings=search_current_prices(query)
    except PriceSourceError: listings=[];errors.append('Retailer listing search unavailable')
    lines=['**Online product search** — these are possible matches, not verified identical variants. Check the name, size and formulation before using a result.']
    sources=[]
    if products:
        lines.append('\n**Product records from Open Beauty Facts**')
        for i,p in enumerate(products[:5],1):
            ingredients=p['ingredients'] or 'Not available in this record.'
            lines.append(f"\n{i}. **{p['brand']} — {p['name']}** · {p['size']} [{i}]  \nIngredients as recorded: {ingredients}")
            sources.append({'title':f"{p['brand']} {p['name']} · {p['size']}",'url':p['source_url'],
                            'text':f"Ingredients as recorded: {ingredients} · Retrieved {p['retrieved_at']}",'kind':'online_product','id':p['id']})
        lines.append('\nThese are community-contributed label records, potentially incomplete, outdated or for another market. Verify the actual pack; missing ingredients do not mean absent.')
    else:
        lines.append('\nNo product-label records were returned. I cannot verify ingredients for this search.')
    if listings:
        lines.append('\n**Retailer listing candidates** (prices may be stale; variants may differ):')
        for p in listings[:5]:
            price=f"{p['currency'] or 'currency unknown'} {p['price']:.2f}" if p['price'] is not None else 'price unknown'
            label=re.sub(r'[\[\]<>\r\n]', '', p['title'])[:180]
            store=re.sub(r'[\[\]<>\r\n]', '', p['store'])[:80]
            direct=product_page(p['url'])
            link=f"[open product page]({direct})" if direct else 'direct product page unavailable'
            lines.append(f"- {store}: {label} — {price}; {link}")
        lines.append('Item prices exclude delivery and may change. Check the exact pack and final total at the store.')
    if errors: lines.append('\nSearch status: '+ '; '.join(errors)+'.')
    pages = search_pages(query,exact=True)
    if pages:
        lines.append('\n**Retailer product pages** · check the exact pack')
        lines.extend(f"- [{page['title']}]({page['url']})" for page in pages[:4])
    return {'text':'\n'.join(lines),'sources':sources,'intent':'online_product'}


HANDLERS = {'offers': handle_offers, 'alternatives': handle_alternatives, 'contains': handle_contains, 'product': handle_product}


def classify(query):
    if PRICE_RE.search(query) and not ALT_RE.search(query):
        return 'offers'
    if ALT_RE.search(query):
        return 'alternatives'
    if re.search(r'\b(does|do|is|has|have)\b', query, re.I) and CONTAINS_RE.search(query):
        return 'contains'
    return 'product'


def respond(query, ctx, pending=None):
    """Return dict(text, sources, intent, [table], [pending], [focus])."""
    query = (query or '').strip()
    if not query:
        return {'text': 'Please type a question.', 'sources': [], 'intent': 'empty'}
    if len(query) > 1000:
        return {'text': 'That message is too long. Please ask a shorter question (under 1,000 characters).', 'sources': [], 'intent': 'empty'}
    safe = safety_reply(query)
    if safe:
        return {'text': safe, 'sources': [], 'intent': 'safety'}
    online_query = online_lookup_query(query) if ctx.get('online_lookup') else None
    if online_query:
        return handle_online_product(online_query)
    products = ctx['products']
    by_id = {p['id']: p for p in products}

    # 1. follow-up to a clarification question
    if pending:
        cands = [by_id[i] for i in pending['ids'] if i in by_id]
        chosen = catalog.pick_from_candidates(query, cands)
        if chosen:
            return HANDLERS[pending['intent']](pending['query'] + ' ' + query, chosen, ctx)

    intent = classify(query)
    resolved = catalog.resolve_variant(query, products)
    has_product = resolved['status'] != 'none' and bool(resolved.get('brand'))

    # 2. product-centred intents need an exact variant
    focus_id = ctx.get('focus')
    if intent in ('offers', 'alternatives', 'contains'):
        if not has_product and focus_id and focus_id in by_id and re.search(r'\b(it|this|that|its|the same)\b', query, re.I):
            return HANDLERS[intent](query, by_id[focus_id], ctx)
        if has_product:
            if resolved['status'] == 'exact':
                return HANDLERS[intent](query, resolved['product'], ctx)
            note = ''
            if resolved.get('size_mismatch'):
                note = f"I could not find a {resolved['size_mismatch']} ml variant of that product in this library."
            return clarify(resolved['candidates'], intent, query, note)
        if intent == 'offers':
            concerns = detect_concerns(query)
            if concerns:
                return handle_discovery(query, concerns, ctx)
            if detect_type(query):
                return {'text': 'Which skin concern or exact product should I look at? I have no verified live prices, so I can only show demo offers '
                                'for specific products, or a label-based shortlist if you tell me your concern (e.g. "oily skin cleanser under ₹500").',
                        'sources': [], 'intent': 'offers'}
            return {'text': 'Which exact product (brand, name and size) should I compare? I have no verified live prices; '
                            'I can only show clearly labelled demo offers for a few products.', 'sources': [], 'intent': 'offers'}

    # 3. stated concern -> guided discovery
    concerns = detect_concerns(query)
    if concerns and not (has_product and resolved['status'] == 'exact' and not re.search(r'recommend|suggest|for my|which|what should|good for|best', query, re.I)):
        return handle_discovery(query, concerns, ctx)

    # 4. named product -> structured record
    if has_product and resolved.get('brand'):
        if resolved['status'] == 'exact':
            return handle_product(query, resolved['product'], ctx)
        return clarify(resolved['candidates'], 'product', query)

    # 5. everything else -> retrieval-augmented answer (or refusal when nothing relevant is retrieved)
    return handle_rag(query, ctx)
