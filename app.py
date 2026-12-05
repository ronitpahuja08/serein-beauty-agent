import base64, io, os
from urllib.parse import quote_plus
import streamlit as st
import requests
from PIL import Image
from backend import build_index, make_documents, read_data, ingredient_check, extract_label_with_gemini, extract_label_local, image_quality, analyse_label, health_check
import catalog
from assistant import respond, online_lookup_query, handle_discovery
from online_products import ProductLookupError
from storefront_products import fetch_storefront_product
from price_sources import sample_listings, search_listings, PriceSourceError

st.set_page_config(page_title='Serein | Beauty, made clearer', page_icon='✳', layout='wide', initial_sidebar_state='expanded')
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600&display=swap');
html, body, [class*="css"], [data-testid="stAppViewContainer"] {font-family:'DM Sans',sans-serif; color:#252d29;}
[data-testid="stAppViewContainer"] {background:#f8f8f3;} [data-testid="stSidebar"] {background:#eaf0e9;}
.block-container {max-width:1100px; padding-top:2.4rem; padding-bottom:4rem;}
h1,h2,h3 {font-family:'Playfair Display',serif; letter-spacing:-.025em; color:#23392d;}
.eyebrow {font-size:11px; font-weight:700; letter-spacing:.17em; color:#748a78; text-transform:uppercase;}
.hero {font-family:'Playfair Display',serif;font-size:clamp(2.7rem,5vw,4.4rem);line-height:1.05;color:#243c2e;letter-spacing:-.04em;margin:.55rem 0 1rem;}
.sub {max-width:640px;font-size:1.05rem;line-height:1.65;color:#68746a;margin-bottom:1.5rem;}
.smalltag {display:inline-block;border:1px solid #c9d7c9;border-radius:30px;padding:6px 12px;font-size:.75rem;color:#46634e;background:#f4f8f1;}
[data-testid="stChatMessage"] {border:1px solid #e4ebe2; border-radius:14px; background:#fff;}
[data-testid="stButton"] button {border-radius:9px; border:1px solid #ccd9ca; color:#284735; background:#fff;}
[data-testid="stButton"] button:hover {border-color:#52745c;color:#284735;}
[data-testid="stSidebar"] .block-container {padding-top:2rem;}
.source-note {color:#6c7b70;font-size:.8rem;line-height:1.5;}
</style>''',unsafe_allow_html=True)
products=catalog.enrich(read_data('products.json')); offers=read_data('demo_offers.json')

@st.cache_data(ttl=60, show_spinner=False)
def health(): return health_check()
with st.sidebar:
    st.markdown('<div class="eyebrow">✳ &nbsp; SEREIN</div>',unsafe_allow_html=True)
    st.caption('A little more clarity for your routine.')
    page=st.radio('Explore', ['Your assistant','Photo shopping guide','Product library','Compare offers','Ingredient check','Image research'],label_visibility='collapsed')
    st.divider()
    st.markdown('**Your assistant**')
    provider=st.selectbox('Answer model',['Local Ollama','Quick source summary','Gemini'],help='Local Ollama uses models installed on this computer. Gemini requires GEMINI_API_KEY.')
    gemini_key=''
    if provider=='Gemini':
        gemini_key=st.text_input('Gemini API key',type='password',help='Used only for this browser session. You can also set GEMINI_API_KEY before launch.')
        st.caption('Questions and retrieved text are sent to Google. A key and available quota are required.')
    elif provider=='Local Ollama': st.caption('Runs on this computer with Ollama. Responses may be slow on some computers.')
    else: st.caption('Fast local retrieval displays the closest matching source excerpt. Ollama provides embeddings.')
    online_lookup=st.checkbox('Search online for named products',value=True,help='Product-search text is sent to Open Beauty Facts and PriceInIndia. Turn off for local-only product records.')
    if online_lookup: st.caption('Named product searches are sent to Open Beauty Facts and PriceInIndia. Avoid personal or health details in those searches.')
    st.divider();st.caption(f"{len(products)} community-contributed product records ({sum(p['india_tagged'] for p in products)} tagged as sold in India) · dated retailer-price search available")
    st.caption('General information only. This assistant cannot diagnose skin conditions.')
    with st.expander('System status'):
        hc=health()
        st.write(('✅' if hc['ollama'] else '❌')+' Ollama '+('reachable' if hc['ollama'] else 'not reachable — start Ollama, or use Gemini'))
        for role,(model,ok) in hc['models'].items(): st.write(('✅' if ok else '⚠️')+f' {role}: `{model}`'+('' if ok else ' (not installed: `ollama pull '+model+'`)'))
        st.write(('✅' if hc['index_file'] else 'ℹ️')+(' vector index cached' if hc['index_file'] else ' index will be built on the first question'))
        st.caption(f"{hc['products']} product records · {hc['guidance']} guidance passages · Gemini key in environment: {'yes' if hc['gemini_key_in_env'] else 'no'}")
        if st.button('Re-check'): health.clear(); st.rerun()

@st.cache_resource(show_spinner=False)
def index(): return build_index()

if page=='Your assistant':
    st.markdown('<div class="eyebrow">A more considered beauty routine</div><div class="hero">Good choices start<br>with good questions.</div><div class="sub">Understand ingredients, explore products, compare variants and get to the details behind the label. Ask in your own words.</div><span class="smalltag">✳ &nbsp; Answers with sources</span> &nbsp; <span class="smalltag">○ &nbsp; Unknown is never treated as “no”</span>',unsafe_allow_html=True)
    st.write('')
    if 'messages' not in st.session_state: st.session_state.messages=[]
    def show_sources(sources):
        if not sources: return
        with st.expander(f'Sources ({len(sources)})'):
            for i,s in enumerate(sources,1):
                kind='Online product record' if s.get('kind')=='online_product' else ('Product record' if s.get('kind')=='product' else (s.get('publisher') or 'Guidance'))
                st.markdown(f"**[{i}] [{s['title']}]({s['url']})** · {kind}  \n{s['text'][:420]}")
    HOW={'rag':'Answered from retrieved guidance and product passages by the selected model, then checked sentence-by-sentence against those passages.',
         'discovery':'Guidance passages for your stated concern, plus a label-based product shortlist built with fixed filters (no model chose the products).',
         'offers':'Exact-variant lookup in the product records and the fictional demo-offer table. No live prices.',
         'alternatives':'Same product type, ranked by shared label-listed actives from the product records.',
         'contains':'Exact text check of the recorded ingredient list.',
         'product':'Structured product record (Open Beauty Facts snapshot).',
         'online_product':'Live lookup of candidate Open Beauty Facts records and dated retailer search results. Check the exact variant and label.',
         'clarify':'Several variants matched, so the assistant asked before comparing.',
         'safety':'Fixed safety boundary; no model or retrieval was used.'}
    if not st.session_state.messages and 'pending_prompt' not in st.session_state:
        st.markdown('**Not sure where to start?**')
        examples=[('What does salicylic acid do?','What does salicylic acid do?'),('Oily skin + blackheads','I have oily skin and blackheads. Suggest a cleanser under ₹500'),
                  ('Compare a cleanser','Compare prices for CeraVe Foaming Cleanser'),('Fragrance check','Does Cetaphil Gentle Skin Cleanser 250 ml contain fragrance?'),
                  ('Find an alternative','Alternatives to The Derma Co Sali-cinamide serum'),('Dry, sensitive skin','Moisturiser for dry sensitive skin')]
        cols=st.columns(3)
        for i,(label,q) in enumerate(examples):
            cols[i%3].button(label,width='stretch',on_click=st.session_state.update,kwargs={'pending_prompt':q})
    for m in st.session_state.messages:
        with st.chat_message(m['role']):
            st.markdown(m['content'])
            if m.get('how'): st.caption('How this was answered: '+m['how'])
            if m.get('table'):
                st.dataframe(m['table'],hide_index=True,width='stretch')
            show_sources(m.get('sources'))
    st.caption('Find products beyond the library: try “Find product The Ordinary Glycolic Acid 7%”.')
    prompt=st.chat_input('Ask about a product, ingredient, concern or price…')
    prompt=prompt or st.session_state.pop('pending_prompt',None)
    if prompt:
        history=st.session_state.messages.copy(); st.session_state.messages.append({'role':'user','content':prompt})
        with st.chat_message('user'): st.markdown(prompt)
        with st.chat_message('assistant'):
            try:
                with st.spinner('Looking through the sources…'):
                    docs,vectors=([],None) if online_lookup and online_lookup_query(prompt) else index()
                    ctx={'docs':docs,'vectors':vectors,'products':products,'offers':offers,'provider':provider,'history':history,
                         'gemini_key':gemini_key,'focus':st.session_state.get('focus'),'online_lookup':online_lookup}
                    result=respond(prompt,ctx,st.session_state.get('clarify'))
                st.session_state.clarify=result.get('pending')
                if result.get('focus') or result.get('intent') in ('offers','alternatives','contains'):
                    if result.get('focus'): st.session_state.focus=result['focus']
                    elif result.get('sources') and result['sources'][0].get('kind')=='product': st.session_state.focus=result['sources'][0].get('id')
                st.markdown(result['text'])
                how=HOW.get(result.get('intent'))
                if how: st.caption('How this was answered: '+how)
                if result.get('table'): st.dataframe(result['table'],hide_index=True,width='stretch')
                show_sources(result.get('sources'))
                st.session_state.messages.append({'role':'assistant','content':result['text'],'sources':result.get('sources'),'table':result.get('table'),'how':how})
            except (requests.RequestException,RuntimeError,ValueError,KeyError,OSError) as exc:
                st.error('Could not reach the selected model or build the local index. Check that Ollama is running and the required models are installed, or check Gemini configuration.')
                st.caption(str(exc)[:250])
    if st.session_state.messages and st.button('Start a new conversation'):
        st.session_state.messages=[];st.session_state.clarify=None;st.session_state.focus=None;st.rerun()

elif page=='Photo shopping guide':
    st.title('Photo shopping guide')
    st.write('Take a photo or upload one, then tell Serein what you want help shopping for. The photo is checked for basic quality on this app’s server. Your selected concern and the product labels determine the shortlist.')
    st.caption('Skin conditions and product suitability cannot be determined by this photo check. Photos stay in the app session and are never sent to a model or retailer.')
    method = st.radio('Photo source', ['Camera', 'Upload'], horizontal=True)
    photo = st.camera_input('Take a photo') if method == 'Camera' else st.file_uploader('Upload a photo', type=['jpg','jpeg','png'])
    concern, concern_key, product_type = st.selectbox('What would you like help with?', [
        ('Dry skin', 'dry', 'moisturiser'), ('Oily skin', 'oily', 'cleanser'),
        ('Sensitive skin', 'sensitive', 'moisturiser'), ('Breakouts or blackheads', 'acne', 'cleanser'),
    ], format_func=lambda choice: choice[0])
    usable = False
    if photo is not None:
        try:
            if photo.size > 5_000_000:
                raise ValueError('Choose a picture smaller than 5 MB.')
            with Image.open(io.BytesIO(photo.getvalue())) as preview:
                if preview.width * preview.height > 16_000_000:
                    raise ValueError('Choose a picture under 16 megapixels.')
            quality = image_quality(photo.getvalue())
            usable = quality['status'] != 'unreadable'
            if not usable: st.warning('The image has too little detail or contrast. Try again in better light.')
            elif quality['status'] == 'blurry': st.info('Photo received. It looks soft or blurry.')
            else: st.success('Photo received and basic quality checked.')
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            st.warning(f'Could not use this photo. {exc}' if isinstance(exc, ValueError) else 'Could not read this photo. Try a JPEG or PNG.')
    if st.button('Show sourced product options', disabled=not usable):
        result = handle_discovery(f'{product_type} for {concern.lower()}', [concern_key],
                                  {'docs':make_documents(), 'products':products, 'provider':'Quick source summary'})
        st.markdown(result['text'])
        for number, source in enumerate(result['sources'], 1):
            st.markdown(f"[{number}. {source['title']}]({source['url']})")

elif page=='Product library':
    st.markdown('<div class="eyebrow">The product library</div>',unsafe_allow_html=True); st.title('Read beyond the front label.')
    st.write('Explore community-contributed product records. Product type, size and the listed actives are derived automatically from each record; details can be incomplete or differ from the product sold in your market—check the packaging before buying.')
    with st.expander('Look up a Plum or Minimalist product link'):
        with st.form('brand_product'):
            product_url = st.text_input('Brand product link')
            submitted = st.form_submit_button('Read brand listing')
        if submitted:
            try:
                record = fetch_storefront_product(product_url)
                st.write(record['title'], record['brand'])
                st.link_button('Open original brand listing', record['url'])
                if record['variants']: st.dataframe(record['variants'], hide_index=True)
                else: st.info('The brand did not supply variant details.')
                st.caption(f"Checked {record['checked']}. See the brand page for ingredients, prices and delivery.")
            except ProductLookupError as exc:
                st.warning(str(exc))
    f1,f2,f3=st.columns([2,1,1])
    query=f1.text_input('Search product or brand',placeholder='Try CeraVe, Mamaearth or cleanser')
    types=['All types']+sorted({p['type'] for p in products})
    ptype=f2.selectbox('Product type',types)
    active=f3.selectbox('Label lists',['Any ingredient']+list(catalog.ACTIVES))
    g1,g2=st.columns(2)
    india=g1.checkbox('Only records tagged as sold in India')
    nofrag=g2.checkbox('Fragrance not listed in record')
    show=[p for p in products if (not query.strip() or catalog.fold(query) in catalog.fold(p['brand']+' '+p['name']+' '+p['type']))
          and (ptype=='All types' or p['type']==ptype) and (active=='Any ingredient' or active in p['actives'])
          and (not india or p['india_tagged']) and (not nofrag or p['fragrance']=='not listed in record')]
    st.caption(f'{len(show)} matching records · Open Beauty Facts · retrieved {products[0]["retrieved_at"] if products else "unknown"}')
    if nofrag: st.caption('“Fragrance not listed” only means the recorded ingredient text has no parfum/fragrance entry. It is not proof the product is fragrance-free.')
    if not show: st.info('No matches in this local library. Try a brand, a shorter search or fewer filters.')
    for p in show[:30]:
        with st.expander(f"{p['display']}  |  {p['size_label']}  |  {p['type']}"):
            st.write('**Label lists (checked actives):**',', '.join(p['actives']) or 'none of the actives we check')
            st.write('**Fragrance:**',p['fragrance'],' · **Tagged as sold in India:**','yes (contributor tag)' if p['india_tagged'] else 'no tag')
            if p['flags']: st.warning('Data caveats: '+', '.join(p['flags']))
            st.write('**Ingredients as listed:**',p['ingredients']); st.write('**Categories:**',p['categories'] or 'Not provided')
            st.link_button('View source record',p['source_url'])
            search_term=quote_plus(p['display']+' '+(p['size'] or ''))
            st.link_button('Search on Nykaa', 'https://www.nykaa.com/search/result/?q='+search_term)
            st.link_button('Search on Amazon India', 'https://www.amazon.in/s?k='+search_term)
            st.caption('Search links are not verified offers. Check the exact size, seller, ingredients and current price on the store.')
    if len(show)>30: st.caption('Showing the first 30 matches. Narrow your search to see more.')
    st.divider()
    st.subheader('Find alternatives')
    st.caption('Candidates are the same product type, ranked by shared label-listed actives. They are not verified substitutes; differences are shown.')
    if show:
        pick=st.selectbox('Choose a product',show[:30],format_func=lambda p:f"{p['display']} · {p['size_label']}")
        if st.button('Find alternatives'):
            alts=catalog.alternatives(pick,products)
            if not alts: st.info('No other product of the same type is in this library.')
            for a in alts:
                p=a['product']
                st.markdown(f"**{p['display']}** · {p['size_label']} · [source]({p['source_url']})  \n"
                            f"Shared actives: {', '.join(a['shared']) or 'none'} · Does not list: {', '.join(a['missing']) or '—'} · Also lists: {', '.join(a['extra']) or '—'} · Fragrance: {p['fragrance']}")

elif page=='Compare offers':
    st.markdown('<div class="eyebrow">The price check</div>',unsafe_allow_html=True);st.title('Compare the full picture.')
    mode=st.radio('Offer source',['Demo offers','Enter offers manually','Recent retailer search','Real dated observations'],horizontal=True)
    if mode=='Demo offers':
        st.warning('DEMO ONLY: The prices and store names below are fictional sample data. They are not live marketplace offers.')
        ids={x['product_id'] for x in offers}; choices=[p for p in products if p['id'] in ids]
        if not choices: st.info('No demo comparisons are available for the current product library.')
        else:
            selected=st.selectbox('Choose an exact product and size',choices,format_func=lambda p:f"{p['display']} · {p['size_label']}")
            known,unknown=catalog.offers_for(selected['id'],offers)
            rows=[{'Store':o['seller'],'Item price (₹)':str(o['price']),'Delivery (₹)':str(o['delivery']),'Delivered total (₹)':str(o['price']+o['delivery']),'Availability':o['stock'],'As of':o.get('as_of','unknown')} for o in known]
            st.markdown('**Ordered by delivered total (delivery known)**')
            if rows: st.dataframe(rows,hide_index=True,width='stretch')
            else: st.caption('No demo offers with a known delivery fee.')
            if unknown:
                st.markdown('**Delivery fee unknown — cannot be ranked**')
                st.dataframe([{'Store':o['seller'],'Item price (₹)':str(o['price']),'Delivery (₹)':'Unknown','Delivered total (₹)':'Unknown','Availability':o['stock'],'As of':o.get('as_of','unknown')} for o in unknown],hide_index=True,width='stretch')
            st.caption('Compare only these exact variants. Out-of-stock offers are still shown. Prices cannot be used to place an order.')
            st.link_button('View product information',selected['source_url'])
    elif mode=='Enter offers manually':
        st.info('Enter prices you have checked yourself. These entries are not verified or refreshed by Serein and are kept only in this session.')
        selected=st.selectbox('Product and variant',products,format_func=lambda p:f"{p['display']} · {p['size_label']}")
        with st.form('manual_comparison'):
            a,b=st.columns(2)
            with a:
                store_a=st.text_input('Store A name',value='Store A'); price_a=st.number_input('Store A item price (₹)',min_value=0.0,step=1.0); known_a=st.checkbox('Store A delivery fee known'); ship_a=st.number_input('Store A delivery fee (₹)',min_value=0.0,step=1.0)
            with b:
                store_b=st.text_input('Store B name',value='Store B'); price_b=st.number_input('Store B item price (₹)',min_value=0.0,step=1.0); known_b=st.checkbox('Store B delivery fee known'); ship_b=st.number_input('Store B delivery fee (₹)',min_value=0.0,step=1.0)
            compare=st.form_submit_button('Compare entered prices')
        if compare:
            if price_a<=0 or price_b<=0: st.error('Enter an item price above zero for each store.')
            else:
                rows=[{'Store':store_a,'Item price (₹)':f"{price_a:.2f}",'Delivery (₹)':f"{ship_a:.2f}" if known_a else 'Unknown','Total (₹)':f"{price_a+ship_a:.2f}" if known_a else 'Unknown'}, {'Store':store_b,'Item price (₹)':f"{price_b:.2f}",'Delivery (₹)':f"{ship_b:.2f}" if known_b else 'Unknown','Total (₹)':f"{price_b+ship_b:.2f}" if known_b else 'Unknown'}]
                st.dataframe(rows,hide_index=True,width='stretch');st.caption('Check that both offers are for this exact variant. Seller, stock, delivery and prices can change.')
                if known_a and known_b:
                    if price_a+ship_a==price_b+ship_b: st.success('The entered delivered totals are equal.')
                    else: st.success(f"The lower entered delivered total is at {store_a if price_a+ship_a<price_b+ship_b else store_b}.")
                else: st.info('A delivery fee is unknown, so the lowest delivered total cannot be determined.')

    elif mode=='Recent retailer search':
        from current_prices import search_current_prices, compare_selected, variant_warnings
        st.info('Free search via independent provider PriceInIndia. Your search is sent to the provider. Its prices are observations, not live checkout quotes; links may be affiliate links.')
        st.caption('The provider says it refreshes prices hourly. Delivery, PIN-specific availability, coupons and bank offers are not included. Verify each size, pack and retailer price before buying.')
        current_query=st.text_input('Search products and retailers',placeholder='e.g. Cetaphil gentle cleanser 125 ml')
        if st.button('Search recent prices'):
            try:
                with st.spinner('Searching retailer listings…'):
                    st.session_state.current_price_rows=search_current_prices(current_query)
                st.session_state.current_price_searched=True;st.session_state.current_price_query=current_query.strip()
                st.session_state.current_price_generation=st.session_state.get('current_price_generation',0)+1
            except PriceSourceError as exc:
                st.error(str(exc));st.session_state.current_price_rows=[];st.session_state.current_price_searched=False
        if st.session_state.get('current_price_searched'):
            st.caption('Results for: ' + st.session_state.get('current_price_query',''))
        selected_current=[]
        for index,item in enumerate(st.session_state.get('current_price_rows',[])):
            with st.expander(f"{item['store']} · {item['title']}"):
                st.write('**Item price:**', f"{item['currency'] or 'currency unknown'} {item['price']:.2f}" if item['price'] is not None else 'Unknown')
                st.write('**Last observed (UTC):**',item['observed_at'] or 'Unknown', ' · **Stock:**', 'Available at observation' if item['in_stock'] is True else ('Out of stock at observation' if item['in_stock'] is False else 'Unknown'))
                if item['age_hours'] is None or item['age_hours'] > 48: st.warning('The observation is old or its age is unknown.')
                st.caption('Shipping and final total are unknown. This listing may be a different size, formulation or bundle from other results.')
                if item['url']: st.link_button('Open offer',item['url'])
                if item['source_url']: st.link_button('Provider listing details',item['source_url'])
                if st.checkbox('Select this listing to compare',key=f"price_select_{st.session_state.get('current_price_generation',0)}_{index}"):
                    selected_current.append(item)
        if selected_current:
            st.markdown('**Compare selected listings**')
            st.caption('First open the listings and check the exact size, formulation, shade and pack count. The provider does not verify product equivalence.')
            for warning in variant_warnings(selected_current): st.warning(warning)
            confirmed=st.checkbox('I checked that these listings are for the same exact product and pack',key=f"price_confirm_{st.session_state.get('current_price_generation',0)}")
            if confirmed and len(selected_current)>=2:
                ranked,excluded=compare_selected(selected_current)
                if len(ranked)>=2:
                    st.dataframe([{'Store':x['store'],'Listing':x['title'],'Item price (₹)':f"{x['price']:.2f}",'Observed (UTC)':x['observed_at']} for x in ranked],hide_index=True,width='stretch')
                    st.caption('Sorted by observed item price only. Delivery, coupons and final checkout totals are unknown; verify availability and price at each store.')
                else: st.info('At least two selected listings need a recent INR price and known in-stock status to compare.')
                for item,reason in excluded:
                    st.caption(f"Excluded {item['store']} · {item['title']}: {reason}.")
            elif confirmed: st.info('Select at least two listings to compare.')
        if st.session_state.get('current_price_searched') and not st.session_state.get('current_price_rows'):
            st.info('No listings returned for this search.')

    else:
        st.info('Rewalto is an independent provider. Readings are dated observations, not live checkout quotes; product availability, prices and shipping may have changed.')
        option=st.radio('Data access',['Free historical samples','Search listings with a Rewalto key'],horizontal=True)
        if option=='Free historical samples':
            st.caption('These real sample records are at least seven days old and are for illustration only. They are different products and must not be compared as equivalent offers.')
            if st.button('Load free samples'):
                try:
                    with st.spinner('Fetching dated samples…'): st.session_state.price_rows=sample_listings()
                    st.session_state.price_mode='sample'
                except PriceSourceError as exc: st.error(str(exc));st.session_state.price_rows=[]
        else:
            st.caption('Provider search may use account credits (published rate: 1 credit per 10 listings). Free-tier eligibility and billing depend on your Rewalto account. Your query and optional PIN are sent to Rewalto.')
            key=st.text_input('Rewalto API key',type='password',help='Kept in this browser session and sent only to the provider over HTTPS.')
            query=st.text_input('Product to search',placeholder='Brand, product name and size')
            store=st.selectbox('Retailer',['All supported','Nykaa','Myntra','Amazon India','Flipkart','BigBasket','Blinkit','Zepto','Instamart'])
            pin=st.text_input('Optional six-digit PIN code',max_chars=6)
            stores={'All supported':None,'Nykaa':'nykaa','Myntra':'myntra','Amazon India':'amazon_in','Flipkart':'flipkart','BigBasket':'bigbasket','Blinkit':'blinkit','Zepto':'zepto','Instamart':'instamart'}
            if st.button('Search dated observations'):
                try:
                    with st.spinner('Checking the provider…'): rows,meta=search_listings(query,key,stores[store],pin or None)
                    st.session_state.price_rows=rows;st.session_state.price_mode='search';st.session_state.price_meta=meta
                except PriceSourceError as exc: st.error(str(exc));st.session_state.price_rows=[]
        rows=st.session_state.get('price_rows',[])
        expected='sample' if option=='Free historical samples' else 'search'
        if rows and st.session_state.get('price_mode')==expected:
            for item in rows:
                minor=item['price_minor']; price=f"{item['currency'] or 'currency unknown'} {minor/100:.2f}" if minor is not None else 'Unknown'
                stock='In stock' if item['in_stock'] is True else ('Out of stock' if item['in_stock'] is False else 'Unknown')
                with st.expander(f"{item['retailer']} · {item['title']}"):
                    st.write('**Recorded price:**',price,' · **Stock at observation:**',stock)
                    st.write('**Pack:**',item['pack'] or 'Unknown',' · **PIN:**',item['pincode'] or 'Unknown')
                    st.write('**Observed at:**',item['observed_at'] or 'Unknown',' · **Freshness:**', 'Stale or unknown' if item['stale'] else 'Within 48 hours')
                    st.caption('Delivery fees and current checkout totals are unknown. Confirm the exact variant and the price on the retailer site.')
                    if item['url']: st.link_button('Open retailer listing',item['url'])
            st.caption(f"{len(rows)} records returned. Search results may represent different sizes or products; no automatic cheapest claim is made.")
        elif st.session_state.get('price_mode')==expected and not rows:
            st.info('No observations were returned for the selected request.')


elif page=='Ingredient check':
    st.markdown('<div class="eyebrow">The ingredient check</div>',unsafe_allow_html=True);st.title('Make sense of the label.')
    st.write('Paste an ingredient list, or read one from a product-label photo, then confirm the text. Exact matching can miss synonyms, and does not determine whether a product is safe or right for you.')
    upload=st.file_uploader('Optional: upload a product-label photo (not a face photo)',type=['png','jpg','jpeg'])
    if upload:
        if upload.size > 5_000_000:
            st.error('Please choose a product-label image smaller than 5 MB.')
        else:
            try:
                raw=upload.getvalue(); image=Image.open(io.BytesIO(raw)); image.load(); st.image(image,caption='Product label',width=350)
                quality=image_quality(raw)
                {'ok':st.success,'blurry':st.warning,'unreadable':st.error}[quality['status']](f"Image check: {quality['message']} (sharpness {quality['sharpness']:.0f})")
                st.caption('The transcription is only a draft. In our own test, a text reader replaced “Parfum” with a different word on a blurred label. Compare every word with the pack before analysing.')
                c1,c2=st.columns(2)
                if c1.button('Read label on this computer (free, can take 1–3 minutes)',disabled=quality['status']=='unreadable'):
                    try:
                        with st.spinner('Reading the label locally…'):
                            st.session_state.label_text=extract_label_local(raw,upload.type); st.session_state.label_confirmed=False
                    except (RuntimeError,ValueError) as exc: st.error(str(exc)[:250])
                if c2.button('Read label with Gemini (sends the image to Google)',disabled=quality['status']=='unreadable'):
                    try:
                        with st.spinner('Reading the label…'):
                            st.session_state.label_text=extract_label_with_gemini(raw,upload.type,gemini_key); st.session_state.label_confirmed=False
                    except (requests.RequestException,RuntimeError,ValueError,KeyError) as exc: st.error(str(exc)[:250])
            except (OSError,ValueError): st.error('Could not read this image. Please use a valid PNG or JPEG, or paste the label text below.')
    if st.session_state.get('label_text','').strip().upper().startswith('NO LEGIBLE'):
        st.warning('No ingredient list could be read from the image. Please retake the photo or paste the text.')
    label=st.text_area('Ingredient list (edit to match the pack exactly)',height=170,placeholder='Paste the ingredients exactly as printed on the product…',key='label_text')
    ingredient=st.text_input('Ingredient to check',placeholder='For example, glycerin')
    if st.button('Check ingredient',type='primary'): st.info(ingredient_check(label,ingredient))
    st.divider()
    st.subheader('Analyse the whole label')
    confirmed=st.checkbox('I have compared this text with the product pack',key='label_confirmed')
    if st.button('Analyse label',disabled=not confirmed):
        if not label.strip() or label.strip().upper().startswith('NO LEGIBLE'):
            st.error('Please paste or confirm an ingredient list first.')
        else:
            r=analyse_label(label,products)
            st.write(f"**{r['count']} ingredients read.**")
            st.write('**Actives we check for that appear in this text:**',', '.join(r['actives']) or 'none of those we check')
            st.write('**Fragrance:**',r['fragrance'] if r['fragrance']!='not listed in record' else 'not found in this text (not proof the product is fragrance-free)')
            if r['unknown']:
                st.warning(f"{len(r['unknown'])} ingredient name(s) do not appear in any of our {len(products)} product records, so we have no information about them (this says nothing about safety): "+', '.join(r['unknown'][:15])+('…' if len(r['unknown'])>15 else ''))
            if r['closest']:
                st.write('**Library records with the most similar ingredient lists** (a lookup aid, not a substitute claim):')
                for j,p in r['closest']: st.markdown(f"- {p['display']} · {p['size_label']} · {round(j*100)}% ingredient-name overlap · [source]({p['source_url']})")
            st.caption('To learn what an ingredient does, ask the assistant; it answers only when its sources support it.')

else:
    st.markdown('<div class="eyebrow">A separate research experiment</div>',unsafe_allow_html=True)
    st.title('What we learned from image models.')
    st.write('We explored whether image classifiers can tell apart a few labelled skin categories in public research datasets. These experiments are not connected to the assistant: no model sees your photos or influences a recommendation.')
    st.warning('Research only: the datasets and models have not been validated for personal skin assessment. They cannot diagnose a condition or determine treatment.')
    import json
    from pathlib import Path
    res_path=Path(__file__).parent/'research'/'image_v2_results.json'
    results=json.loads(res_path.read_text(encoding='utf8')) if res_path.exists() else {'tasks':{}}
    info={'acne_type':('Acne type (5 dataset labels)','Blackheads, cysts, papules, pustules and whiteheads; one image per source group.','https://www.kaggle.com/datasets/tiswan14/acne-dataset-image'),
          'scin':('SCIN conditions (5 dataset labels)','Acne, allergic contact dermatitis, eczema, folliculitis and urticaria from the Google SCIN dataset; one image per case.','https://github.com/google-research-datasets/scin'),
          'acne04':('ACNE04 severity (4 grades)','Acne severity labels from the ACNE04 academic dataset.','https://github.com/xpwu95/LDL')}
    pc=lambda x:f'{100*x:.1f}%'
    shown=0
    for key,t in results.get('tasks',{}).items():
        sm=(t.get('nested_cv_v2') or {}).get('summary')
        if not sm: continue
        shown+=1
        name,desc,link=info.get(key,(key,'',None))
        st.subheader(name)
        st.caption(desc+f" {t.get('n_images','?')} images.")
        acc,f1=sm['accuracy'],sm['macro_f1']; base=t.get('majority_class_baseline',{})
        c1,c2,c3=st.columns(3)
        c1.metric('Accuracy',pc(acc['mean_over_repeats']),help='95% interval: '+' to '.join(pc(v) for v in acc['ci95_group_bootstrap']))
        c2.metric('Macro F1',pc(f1['mean_over_repeats']),help='Averages the F1 score of every label equally, so rare labels count as much as common ones.')
        if base: c3.metric('Baseline',pc(base['accuracy']),help=f"Always predicting the most common label ('{base.get('class')}').")
        st.caption(f"95% interval for accuracy: {pc(acc['ci95_group_bootstrap'][0])} to {pc(acc['ci95_group_bootstrap'][1])}. Measured with nested cross-validation grouped by source image, so settings were chosen without looking at the images they were scored on.")
        per=sm.get('per_class_mean_over_repeats',{})
        if per:
            st.dataframe([{'Label':(f'Grade {k}' if k.isdigit() else k),'Recall':pc(v['recall']),'Precision':pc(v['precision'])} for k,v in per.items()],hide_index=True,width='stretch')
        v1=(t.get('nested_cv_v1_fixed_config_same_folds') or {}).get('summary')
        if v1:
            better=sm['accuracy']['ci95_group_bootstrap'][0]>v1['accuracy']['ci95_group_bootstrap'][1]
            st.caption(f"For comparison, our earlier fixed setup scored {pc(v1['accuracy']['mean_over_repeats'])} on the same folds. "+("The new setup is better, and the two 95% intervals do not overlap." if better else "The larger tuning search did not clearly improve on it."))
        ft_path=Path(__file__).parent/'research'/'acne04_finetune_results.json'
        if key=='acne04' and ft_path.exists():
            ft=json.loads(ft_path.read_text(encoding='utf8'))['test_selected_head']; cm=ft['confusion']
            st.markdown('**Newer experiment: fine-tuned model**')
            c1,c2,c3=st.columns(3)
            c1.metric('Accuracy',pc(ft['accuracy']),help=f"{ft['correct']}/{ft['n']} held-out test images.")
            c2.metric('Macro F1',pc(ft['macro_f1']),help='Averages the F1 score of every grade equally, so rare grades count as much as common ones.')
            c3.metric('Baseline',pc(max(map(sum,cm))/ft['n']),help='Always predicting the most common grade in this test set.')
            st.caption(f"ConvNeXt-Tiny fine-tuned end to end at 448 px on the official ACNE04 split: {ft['correct']} of {ft['n']} test images correct (duplicates of training images removed). The training epoch was chosen on a separate validation slice and the test images were scored once. This split was used in earlier experiments, so it is not a blind test, and it is not directly comparable with the cross-validation figure above. One split, one seed; below our 90% goal.")
            st.dataframe([{'Label':f'Grade {k}','Recall':f"{cm[k][k]}/{sum(cm[k])}",'Precision':f"{cm[k][k]}/{sum(r[k] for r in cm)}"} for k in range(4)],hide_index=True,width='stretch')
        if link: st.link_button('View the dataset',link)
    if not shown:
        st.info('No research results file was found.')
    st.divider()
    st.caption('Limits: no healthy-skin category; grouping by file name or image hash does not prove that different images come from different people; skin-tone coverage is not established. Raw images and trained weights stay outside this app and are not distributed.')
