import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import backend
import catalog
from chat_flow import shopping_reply


class ChatFlowTests(unittest.TestCase):
    def setUp(self):
        self.products = catalog.enrich(backend.read_data('products.json'))

    def send(self, message, state, photo=None):
        return shopping_reply(message, photo, state, {}, self.products, lambda:([],None))

    def test_photo_to_shortlist_uses_stated_concern_and_budget(self):
        state = {}
        self.assertIn('What would you like help with', self.send('Help me choose a face wash', state, b'photo')['text'])
        self.assertIn('How old', self.send('Blackheads', state)['text'])
        self.assertIn('budget', self.send('22', state)['text'])
        with patch('chat_flow.search_current_prices',return_value=[]):
            result = self.send('500',state)
        self.assertIn('salicylic acid',result['text'].lower())
        self.assertIn('500',result['text'])
        self.assertIn('Find on Nykaa',result['text'])
        self.assertTrue(result['sources'])
        self.assertNotIn('interview',state)

    def test_named_product_routes_to_retail_search_without_an_index(self):
        with patch('chat_flow.search_current_prices',return_value=[]) as search:
            result = self.send('I want CeraVe Foaming Cleanser 236 ml', {})
        self.assertIn('236',search.call_args.args[0])
        self.assertIn('retailer listings',result['text'])

    def test_photo_diagnosis_redirect_preserves_follow_up(self):
        state = {}
        self.assertIn('can’t establish',self.send('What do I have?',state,b'photo')['text'])
        self.assertIn('budget',self.send('I want a cleanser for dryness, age 24',state)['text'])
