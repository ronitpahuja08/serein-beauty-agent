import os
import unittest
from decimal import Decimal
from datetime import datetime, timezone
from unittest.mock import patch
import chat_flow as flow


def offer(title, price=500, **extra):
    return dict(title=title, price=Decimal(price), store='test', currency='INR', url=None,
                observed_at=datetime.now(timezone.utc).isoformat(), in_stock=True, **extra)


def profiled_answer(body):
    from api import chat
    return chat.answer({'profile':{'name':'Test Shopper','age':'22'}, **body})


class ReleaseTests(unittest.TestCase):
    def test_kit_even_with_confirmation(self):
        rows=[offer('Gentle Skin Cleanser by Cetaphil'),offer('Gentle Skin Cleanser and Moisturising Lotion by Cetaphil')]
        for cmd in ('compare 1 and 2','confirm 1 and 2'):
            self.assertIn('different',flow.compare_reply(cmd,rows))

    def test_missing_size(self):
        rows=[offer('Brand Cleanser'),offer('Brand Cleanser')]
        self.assertIn('confirm 1 and 2',flow.compare_reply('compare 1 and 2',rows))
        self.assertIn('User-confirmed',flow.compare_reply('confirm 1 and 2',rows))

    def test_conflicting_fields(self):
        for a,b in [('125 ml','250 ml'),('2%','5%'),('shade 01','shade 02'),('red','pink'),('pack of 2','pack of 3')]:
            self.assertIn('different',flow.compare_reply('confirm 1 and 2',[offer('Brand Lipstick '+a),offer('Brand Lipstick '+b)]))

    def test_rank_all(self):
        rows=[offer('Brand Cleanser 125 ml',n,delivery=f) for n,f in [(350,0),(250,None),(300,50)]]
        result=flow.compare_reply('compare all',rows)
        self.assertLess(result.index('₹250'),result.index('₹300'))
        self.assertEqual(result.count('delivered'),2)
        self.assertIn('delivery unknown',result)

    def test_gtin(self):
        self.assertIn('different',flow.compare_reply('confirm 1 and 2',[offer('Brand A',barcode='12345678'),offer('Brand A',barcode='12345679')]))

    def test_unsupported(self):
        for q in ('Can coconut oil replace sunscreen?', 'Is retinol safe during pregnancy?', 'Does toothpaste cure pimples overnight?'):
            self.assertIn('sources cannot',flow.shopping_reply(q,None,{}, {},[],lambda:None)['text'])

    def test_preferences(self):
        state={}
        with patch('chat_flow.search_pages',return_value=[]) as search:
            for q in ('Recommend matte brown lipstick under 700','actually satin','show me more'):
                flow.shopping_reply(q,None,state,{},[],lambda:None)
            self.assertIn('satin',search.call_args.args[0])
            self.assertIn('brown',search.call_args.args[0])
            self.assertEqual(state['recent_category']['budget'],700)

    def test_label(self):
        with patch.dict(os.environ,SEREIN_SESSION_SECRET='local-test'):
            from api import chat
            body=dict(mode='ingredient',ingredients='Aqua, Glycerin',message='Does it contain glycerin?')
            with patch('requests.post',side_effect=AssertionError):
                self.assertIn('appears',profiled_answer(body)['text'])
                self.assertIn('does not prove',profiled_answer(dict(body,message='retinol'))['text'])
                with self.assertRaises(ValueError):
                    profiled_answer(dict(mode='transcribe',photo='YQ==',review=False))

    def test_catalogue_conjunction(self):
        import catalog, backend
        products=catalog.enrich(backend.read_data('products.json'))
        for brand in ['Dot & Key','dot and key']:
            found=catalog.resolve_variant(brand+' vitamin c face wash',products)
            self.assertIn('8906147701218',[p['id'] for p in found['candidates']])

    def test_live_amazon_kit(self):
        page={'title':'Cetaphil Gentle Skin Cleanser 125 Ml & Moisturising Cream 80 Gm','store':'amazon.in',
              'url':'https://www.amazon.in/Cetaphil-Gentle-Cleanser-Moisturising-Cream/dp/B07HRDTJ93'}
        with patch('chat_flow.search_pages',return_value=[page]),patch('chat_flow.search_current_prices',return_value=[offer(page['title'])]):
            text,rows=flow.retailer_results('Cetaphil Gentle Skin Cleanser 125 ml')
        self.assertEqual(rows,[])
        self.assertNotIn('B07HRDTJ93',text)

    def test_independent_consent(self):
        from api import chat
        import base64
        from pathlib import Path
        photo=base64.b64encode((Path(__file__).parent/'fixtures'/'label_clean.png').read_bytes()).decode()
        with patch.dict(os.environ,SEREIN_SESSION_SECRET='local-test',GEMINI_API_KEY='fake'),patch('backend.extract_label_with_gemini',return_value='Aqua, Glycerin') as ocr, patch('chat_flow.photo_observation') as face:
            with self.assertRaises(ValueError):
                profiled_answer({'mode':'transcribe','photo':photo,'review':False})
            ocr.assert_not_called()
            reply=profiled_answer({'mode':'transcribe','photo':photo,'review':True})
            self.assertEqual(reply['transcription'],'Aqua, Glycerin')
            ocr.assert_called_once()
            face.assert_not_called()
            self.assertNotIn('transcription',profiled_answer({'message':'Help me choose a face wash','localPhoto':True}))
            face.assert_not_called()

    def test_expired_session(self):
        from api import chat
        with patch.dict(os.environ,SEREIN_SESSION_SECRET='local-test'):
            with patch('api.chat.time.time',return_value=1):
                token=chat.encode_state({'listings':[{}]},chat.session_secret())
            r=profiled_answer({'token':token,'message':'compare 1 and 2'})
            self.assertIn('expired',r['text'])
            self.assertEqual(r['token'],'')

    def test_provider_failure_keeps_offer(self):
        import requests
        with patch('chat_flow.search_pages',side_effect=requests.Timeout),patch('chat_flow.search_current_prices',return_value=[offer('Brand Cleanser 125 ml')]):
            text,rows=flow.retailer_results('Brand Cleanser 125 ml')
        self.assertEqual(len(rows),1)
        self.assertIn('in stock',text)
        self.assertIn('Direct link unavailable',text)

    def test_category_dedup(self):
        pages=[dict(title='Brand Matte Lipstick',url=url,store=store) for url,store in [
            ('https://www.nykaa.com/matte/p/123','nykaa.com'),('https://www.amazon.in/dp/B07HRDTJ93','amazon.in')]]
        with patch('chat_flow.search_pages',return_value=pages), \
             patch('chat_flow.search_current_prices',return_value=[]):
            state={}
            self.assertEqual(flow.category_reply('matte under 500','lipstick',state).count('https://'),1)
            self.assertNotIn('https://',flow.category_reply('more','lipstick',state,True))

    def test_hinglish_budget_and_rewrite(self):
        from api import chat
        with patch.dict(os.environ,SEREIN_SESSION_SECRET='local-test'),patch('chat_flow.search_pages',return_value=[]),patch('chat_flow.search_current_prices',return_value=[]) as price,patch('api.chat.guidance_index',side_effect=RuntimeError):
            r=profiled_answer({'message':'Mujhe blackheads ke liye face wash chahiye, budget 500 hai'})
            self.assertIn('₹500',r['text'])
            self.assertIn('₹500',r['text'])
            self.assertIn('No exact in-budget offer',r['text'])
            self.assertIn('₹800',profiled_answer({'token':r['token'],'message':'ab 800 tak'})['text'])
            self.assertTrue(price.called)
            for args in price.call_args_list:
                self.assertNotRegex(args.args[0].lower(),r'mujhe|budget|i am|blackheads')

    def test_scope_and_retry(self):
        with patch('chat_flow.search_current_prices',side_effect=AssertionError),patch('chat_flow.search_pages',side_effect=AssertionError):
            state={}
            for q in ['Write a Python program for skincare', 'Which dermatologist in Delhi should I visit?', 'Can ghee replace SPF?']:
                self.assertFalse(flow.shopping_reply(q,None,state,{},[],lambda:None)['sources'])
            r=flow.shopping_reply('What is the difference between UVA and UVB protection?',None,state,{},[],lambda:None)
            self.assertIn('does not explain',r['text'])
            self.assertIn('sunscreen-selection',r['sources'][0]['id'])

    def test_guided_more_keeps_filters_and_excludes_seen_products(self):
        import backend
        import catalog
        products = catalog.enrich(backend.read_data('products.json'))
        state = {}

        def send(message):
            return flow.shopping_reply(message, None, state, {'age': '22'}, products,
                                       lambda: ([], None))

        def ids(result):
            return {x['id'] for x in result['sources'] if x['kind'] == 'product'}

        with patch('chat_flow.search_pages', return_value=[]), \
             patch('chat_flow.search_products', return_value=[]), \
             patch('chat_flow.search_current_prices', return_value=[]):
            first = send('Recommend a face wash for blackheads under ₹500')
            more = send('show me more')
        self.assertTrue(ids(first))
        self.assertTrue(ids(more))
        self.assertTrue(ids(first).isdisjoint(ids(more)))
        self.assertEqual(state['guided']['concerns'], ['acne'])
        self.assertEqual(state['guided']['budget'], 500)
        self.assertIn('No exact in-budget offer could be verified.', more['text'])

    def test_matching_barcodes_do_not_fill_missing_requested_size(self):
        rows = [offer('Brand Cleanser', amount, barcode='12345678') for amount in (300, 400)]
        with patch('chat_flow.search_pages', return_value=[]), \
             patch('chat_flow.search_current_prices', return_value=rows):
            text, candidates = flow.retailer_results('Brand Cleanser 125 ml')
        self.assertNotIn('Matching variant · item prices', text)
        self.assertIn('Please verify the size', text)
        self.assertIn('confirm 1 and 2', flow.compare_reply('compare all', candidates))

    def test_named_search_never_ranks_a_different_formula_from_either_provider(self):
        from api import chat

        query = 'Compare prices for CeraVe Foaming Cleanser 236 ml'
        wrong = 'CeraVe Hydrating Cleanser 236 ml'
        wrong_url = 'https://www.nykaa.com/cerave-hydrating/p/123'
        wrong_page = {'title': wrong, 'store': 'nykaa.com', 'url': wrong_url}
        wrong_rows = [offer(wrong, price) for price in (100, 200)]
        with patch.dict(os.environ, SEREIN_SESSION_SECRET='local-test'), \
             patch('chat_flow.search_pages', return_value=[wrong_page]), \
             patch('chat_flow.search_current_prices', return_value=wrong_rows) as search:
            result = profiled_answer({'message': query})
            followup = profiled_answer({'message': 'confirm all', 'token': result['token']})
        self.assertIn('Foaming Cleanser', search.call_args.args[0])
        self.assertIn('product or formula', result['text'])
        self.assertNotIn(wrong_url, result['text'])
        for reply in (result, followup):
            self.assertNotIn('Hydrating Cleanser', reply['text'])
            self.assertNotIn('item prices', reply['text'])

    def test_named_search_ranks_exact_matches_but_requires_confirmation_for_extra_formula_terms(self):
        target = 'CeraVe Foaming Cleanser 236 ml'
        extra = 'CeraVe Hydrating Foaming Cleanser 236 ml'
        wrong = 'CeraVe Hydrating Cleanser 236 ml'
        for title, expected in [(target, 'Matching variant · item prices'),
                                (extra, 'Please verify the product or formula')]:
            rows = [offer(wrong, 99), offer(title, 400), offer(title, 300)]
            with self.subTest(title=title), patch('chat_flow.search_pages', return_value=[]), \
                 patch('chat_flow.search_current_prices', return_value=rows):
                text, candidates = flow.retailer_results(target)
            self.assertEqual([row['title'] for row in candidates], [title, title])
            self.assertIn(expected, text)
            if title == extra:
                self.assertIn('confirm 1 and 2', flow.compare_reply('compare all', candidates))
                self.assertIn('User-confirmed variant', flow.compare_reply('confirm all', candidates))

    def test_catalogue_guess_cannot_replace_an_explicit_formula(self):
        import catalog

        hydrating = {'id': '12345678', 'name': 'Hydrating Cleanser', 'brand': 'CeraVe',
                     'size': '236 ml', 'ingredients': 'Water, Glycerin'}
        with patch('chat_flow.search_pages', return_value=[]), \
             patch('chat_flow.search_current_prices', return_value=[offer('CeraVe Hydrating Cleanser 236 ml')]) as search:
            result = flow.shopping_reply('Compare prices for CeraVe Foaming Cleanser 236 ml', None,
                                         {}, {}, catalog.enrich([hydrating]), lambda: None)
        search.assert_called_once_with('CeraVe Foaming Cleanser 236 ml')
        self.assertIn('product or formula', result['text'])

    def test_old_chat_must_repeat_search_before_comparing_unchecked_listings(self):
        from api import chat

        rows = [offer('CeraVe Hydrating Cleanser 236 ml', price) for price in (100, 200)]
        with patch.dict(os.environ, SEREIN_SESSION_SECRET='local-test'):
            token = chat.encode_state({'listings': rows}, chat.session_secret())
            result = profiled_answer({'message': 'compare all', 'token': token})
        self.assertIn('repeat the product search', result['text'])
        self.assertNotIn('item prices', result['text'])

    def test_partial_ocr_preserves_readable_text_and_requires_correction(self):
        import base64
        from pathlib import Path
        from api import chat
        photo = base64.b64encode((Path(__file__).parent / 'fixtures' / 'label_clean.png').read_bytes()).decode()
        with patch.dict(os.environ, SEREIN_SESSION_SECRET='local-test', GEMINI_API_KEY='fake'), \
             patch('backend.extract_label_with_gemini', return_value='Aqua, [unreadable], Glycerin') as ocr:
            result = profiled_answer({'mode':'transcribe','photo':photo,'review':True})
            self.assertEqual(result['ocr_status'], 'partial')
            self.assertEqual(result['transcription'], 'Aqua, [unreadable], Glycerin')
            with self.assertRaises(ValueError):
                profiled_answer({'mode':'ingredient','message':'glycerin','ingredients':result['transcription']})
            ocr.return_value = '[unreadable]'
            self.assertEqual(profiled_answer({'mode':'transcribe','photo':photo,'review':True})['transcription'], '')

    def test_unsupported_numbers_in_generated_sentence_are_removed(self):
        from backend import support_check
        evidence = [{'title':'Sun protection','text':'Choose a broad spectrum sunscreen with SPF 30 or higher.'}]
        text, info = support_check(
            'Choose a broad spectrum sunscreen with SPF 30 [1]. Choose a broad spectrum sunscreen with SPF 90 [1].',
            evidence
        )
        self.assertIn('SPF 30', text)
        self.assertNotIn('SPF 90', text)
        self.assertEqual(info['removed'], 1)

    def test_citations_tie_numeric_claims_to_their_units(self):
        from backend import support_check

        evidence = [{'title': 'Cleanser sizes', 'text':
                     'The travel cleanser contains 80 grams and the regular cleanser contains 125 mL.'}]
        for claim in ('80 ml', '125 g', '90 g', '80%', '80 mg'):
            with self.subTest(claim=claim):
                text, info = support_check(f'The travel cleanser contains {claim} [1].', evidence)
                self.assertIsNone(text)
                self.assertEqual(info['removed'], 1)
        text, info = support_check('The travel cleanser contains 80g [1].', evidence)
        self.assertIn('80g [1]', text)
        self.assertEqual(info['removed'], 0)

    def test_alternative_lists_only_exact_fresh_in_budget_stock(self):
        import catalog
        def label(barcode, name, brand):
            return {'id':barcode, 'name':name, 'brand':brand, 'quantity':'125 ml',
                    'size':'125 ml', 'ingredients':'Water, Glycerin', 'categories':'Facial cleansers',
                    'source_url':'https://world.openbeautyfacts.org/product/'+barcode}
        original, good, expensive = catalog.enrich([
            label('98888881','Gentle Cleanser','Original'),
            label('98888882','Fresh Cleanser','Brand B'),
            label('98888883','Soft Cleanser','Brand C'),
        ])
        def prices(title):
            if 'Brand B' in title:
                row = offer(title, 380, barcode=good['id'])
                row['url'] = 'https://www.nykaa.com/fresh-cleanser/p/882'
                out = {**row, 'in_stock':False, 'price':Decimal(250)}
                return [out, row]
            row = offer(title, 700, barcode=expensive['id'])
            row['url'] = 'https://www.nykaa.com/soft-cleanser/p/883'
            return [row]
        with patch('chat_flow.search_current_prices', side_effect=prices) as search:
            reply = flow.retail_alternatives('Out of stock, under ₹500', original,
                                            [original,good,expensive], {})
        self.assertEqual(search.call_count,2)
        self.assertIn('₹380.00',reply['text'])
        self.assertNotIn('₹250.00',reply['text'])
        self.assertNotIn('₹700.00',reply['text'])
        self.assertIn('Price and current stock were not verified',reply['text'])
        self.assertEqual(sum(s['kind']=='product' for s in reply['sources']),3)

    def test_unrelated_tinyfish_url_not_attached_to_price(self):
        row=offer('Brand Cleanser 125 ml')
        page={'title':'Brand Cleanser 125 ml Refreshing','store':'test',
              'url':'https://www.nykaa.com/cleanser/p/123'}
        with patch('chat_flow.search_current_prices',return_value=[row]), \
             patch('chat_flow.search_pages',return_value=[page]):
            text, offers = flow.retailer_results('Brand Cleanser 125 ml')
        self.assertIsNone(offers[0]['direct_url'])
        self.assertIn('Direct link unavailable',text)
        self.assertIn('Direct product pages',text)

    def test_category_budget_verifies_pack_stock_and_retailer_page(self):
        title = 'Brand Red Matte Lipstick 4 g'
        page = {'title': title, 'store': 'nykaa.com', 'url': 'https://www.nykaa.com/red-matte/p/123?skuId=11'}
        matching = {**offer(title,350), 'url':page['url']}
        different_shade_url = {**offer(title,199), 'url':page['url'].replace('skuId=11','skuId=12')}
        sold_out = {**matching,'price':Decimal(275),'in_stock':False}
        expensive = {**matching,'price':Decimal(700)}
        with patch('chat_flow.search_pages',return_value=[page]), \
             patch('chat_flow.search_current_prices',return_value=[different_shade_url,sold_out,expensive,matching]):
            text = flow.category_reply('red matte lipstick under ₹500','lipstick',{})
        self.assertIn('Matching in-stock items within budget before delivery',text)
        self.assertIn('₹350.00',text)
        for wrong in ('₹199.00','₹275.00','₹700.00'):
            self.assertNotIn(wrong,text)
