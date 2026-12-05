import os
import unittest
from decimal import Decimal
from datetime import datetime, timezone
from unittest.mock import patch
import chat_flow as flow


def offer(title, price=500, **extra):
    return dict(title=title, price=Decimal(price), store='test', currency='INR', url=None,
                observed_at=datetime.now(timezone.utc).isoformat(), in_stock=True, **extra)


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
                self.assertIn('appears',chat.answer(body)['text'])
                self.assertIn('does not prove',chat.answer(dict(body,message='retinol'))['text'])
                with self.assertRaises(ValueError):
                    chat.answer(dict(mode='transcribe',photo='YQ==',review=False))
