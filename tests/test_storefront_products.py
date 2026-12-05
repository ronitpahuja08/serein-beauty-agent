import unittest
from unittest.mock import Mock, patch

from online_products import ProductLookupError
from storefront_products import fetch_storefront_product


class StorefrontTests(unittest.TestCase):
    @patch('storefront_products.requests.get')
    def test_product_variants_stay_separate_and_tracking_query_is_removed(self, get):
        get.return_value = Mock(status_code=200)
        get.return_value.json.return_value = {
            'title':'Cleanser', 'vendor':'Plum',
            'variants':[{'title':'30 ml','available':True}, {'title':'50 ml','available':False}],
        }
        result = fetch_storefront_product('https://plumgoodness.com/products/cleanser?variant=123')
        self.assertEqual(result['url'], 'https://plumgoodness.com/products/cleanser')
        self.assertEqual([x['Stock shown by brand'] for x in result['variants']], ['In stock','Out of stock'])
        self.assertEqual(get.call_args.args[0], result['url'] + '.js')
        self.assertFalse(get.call_args.kwargs['allow_redirects'])

    @patch('storefront_products.requests.get')
    def test_rejects_unsupported_hosts_credentials_and_paths(self, get):
        for url in ['https://plumgoodness.com.example.com/products/a',
                    'https://someone@plumgoodness.com/products/a',
                    'https://plumgoodness.com/products/../a']:
            with self.assertRaises(ProductLookupError):
                fetch_storefront_product(url)
        get.assert_not_called()
