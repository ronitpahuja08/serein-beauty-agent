import sys, unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from price_sources import normalize_listing,search_listings,sample_listings,PriceSourceError
class Response:
 status_code=200;ok=True
 def raise_for_status(self): pass
 def json(self):return {'data':[{'id':'1','retailer':'nykaa','title':'Cleanser','packSizeRaw':'100 ml','latest':{'priceMinor':49900,'currency':'INR','inStock':True,'observedAt':'2026-12-01T00:00:00Z'}}],'meta':{'credits':{'charged':1}}}
class PriceTests(unittest.TestCase):
 def test_missing_price_is_unknown_and_url_restricted(self):
  x=normalize_listing({'url':'javascript:alert(1)','latest':{'priceMinor':None,'inStock':None}});self.assertIsNone(x['price_minor']);self.assertIsNone(x['in_stock']);self.assertIsNone(x['url']);self.assertTrue(x['stale'])
 def test_age_and_price(self):
  t=(datetime.now(timezone.utc)-timedelta(days=5)).isoformat();x=normalize_listing({'latest':{'priceMinor':12000,'currency':'INR','observedAt':t}});self.assertTrue(x['stale']);self.assertEqual(x['price_minor'],12000)
 def test_future_timestamp_is_not_called_fresh(self):
  t=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat();x=normalize_listing({'latest':{'observedAt':t}});self.assertTrue(x['stale']);self.assertIsNone(x['age_hours'])
 def test_unsafe_prices_are_unknown(self):
  for value in [True,-2,'123']:
   self.assertIsNone(normalize_listing({'latest':{'priceMinor':value}})['price_minor'])
 def test_key_header_and_request_limits(self):
  with patch('price_sources.requests.get',return_value=Response()) as req:
   rows,meta=search_listings('cleanser','test-secret','nykaa','110001')
  self.assertEqual(req.call_args.kwargs['headers']['Authorization'],'Bearer test-secret');self.assertNotIn('test-secret',str(req.call_args.args));self.assertEqual(req.call_args.kwargs['params']['limit'],10);self.assertEqual(rows[0]['price_minor'],49900)
 def test_invalid_pincode_and_retailer_do_not_call_network(self):
  with patch('price_sources.requests.get') as req:
   with self.assertRaises(PriceSourceError):search_listings('x','key','nykaa','123')
   with self.assertRaises(PriceSourceError):search_listings('x','key','evil')
   req.assert_not_called()
 def test_auth_and_exhausted_are_not_empty_results(self):
  for status in (401,402,429,500):
   r=Response();r.status_code=status;r.ok=False
   with patch('price_sources.requests.get',return_value=r):
    with self.assertRaises(PriceSourceError):search_listings('x','key')
if __name__=='__main__':unittest.main()
