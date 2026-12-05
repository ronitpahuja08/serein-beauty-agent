import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import requests

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from online_products import search_products, ProductLookupError
from assistant import online_lookup_query, handle_online_product, respond

class Response:
    def __init__(self, body): self.body=body
    def raise_for_status(self): pass
    def json(self): return self.body

class OnlineProductTests(unittest.TestCase):
    def test_search_normalises_unknown_ingredients_and_rejects_unsafe_codes(self):
        data={'products':[{'code':'12345678','product_name':'Test [cleanser]','brands':'Brand','quantity':'100 ml'},
                          {'code':'../evil','product_name':'Evil'}, {'code':'12345678','product_name':'Duplicate'}]}
        with patch('online_products.requests.get',return_value=Response(data)):
            rows=search_products('Brand cleanser')
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['ingredients'],'')
        self.assertEqual(rows[0]['source_url'],'https://world.openbeautyfacts.org/product/12345678')
        self.assertNotIn('[',rows[0]['name'])

    def test_network_error_is_not_no_results(self):
        with patch('online_products.requests.get',side_effect=requests.Timeout):
            with self.assertRaises(ProductLookupError): search_products('Brand cleanser')

    def test_only_product_searches_without_personal_history_trigger(self):
        self.assertEqual(online_lookup_query('Find product The Ordinary Glycolic Acid 7%'),'The Ordinary Glycolic Acid 7%')
        self.assertEqual(online_lookup_query('Find Cetaphil cleanser 125ml'),'Cetaphil cleanser 125ml')
        for q in ['What is salicylic acid?', 'Find cleanser for my acne', 'Find product for my rash', 'Find product while pregnant']:
            self.assertIsNone(online_lookup_query(q))

    def test_response_reports_missing_label_and_provider_failure(self):
        with patch('assistant.search_online_products',side_effect=ProductLookupError), patch('assistant.search_current_prices',return_value=[]):
            answer=handle_online_product('Brand serum')
        self.assertIn('cannot verify ingredients',answer['text'])
        self.assertIn('unavailable',answer['text'])
        self.assertEqual(answer['sources'],[])

    def test_enabled_request_routes_before_local_catalogue(self):
        with patch('assistant.search_online_products',return_value=[]), patch('assistant.search_current_prices',return_value=[]):
            answer=respond('Find product Brand Serum',{'online_lookup':True})
        self.assertEqual(answer['intent'],'online_product')
        self.assertIn('No product-label records',answer['text'])

if __name__=='__main__': unittest.main()
