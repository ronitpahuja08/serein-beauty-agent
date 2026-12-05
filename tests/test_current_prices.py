import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from current_prices import search_current_prices
from price_sources import PriceSourceError

class Response:
    def __init__(self, body): self.body = body
    def raise_for_status(self): pass
    def json(self): return self.body

def response(products):
    return Response({'result': {'structuredContent': {'products': products}}})

class CurrentPricesTests(unittest.TestCase):
    def test_search_preserves_individual_variants_and_unknowns(self):
        data = [{'title':'Cleanser 125ml','price':367,'currency':'INR','outOfStock':False,
                 'lastUpdated':datetime.now(timezone.utc).timestamp(),'productUrl':'https://example.com/a'},
                {'title':'Cleanser bundle','price':True,'outOfStock':None,'productUrl':'javascript:bad'}]
        with patch('current_prices.requests.post', return_value=response(data)) as request:
            rows = search_current_prices('cleanser 125ml')
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['price'], 367)
        self.assertTrue(rows[0]['in_stock'])
        self.assertIsNone(rows[1]['price'])
        self.assertIsNone(rows[1]['in_stock'])
        self.assertIsNone(rows[1]['url'])
        self.assertEqual(request.call_args.kwargs['json']['params']['arguments']['per_page'], 20)

    def test_rejects_future_time_and_invalid_query(self):
        with patch('current_prices.requests.post', return_value=response([{'lastUpdated':9999999999}])):
            self.assertIsNone(search_current_prices('abc')[0]['observed_at'])
        with patch('current_prices.requests.post') as request:
            with self.assertRaises(PriceSourceError): search_current_prices('x')
            request.assert_not_called()

    def test_provider_error_is_not_empty_success(self):
        with patch('current_prices.requests.post', return_value=Response({'error':{'message':'fail'}})):
            with self.assertRaises(PriceSourceError): search_current_prices('test')

if __name__ == '__main__': unittest.main()
