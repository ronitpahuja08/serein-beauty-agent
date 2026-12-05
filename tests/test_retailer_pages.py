import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from retailer_pages import product_page, same_product, search_pages


class RetailerPageTests(unittest.TestCase):
    def test_only_product_paths_and_variant_parameters(self):
        self.assertEqual(product_page('https://www.nykaa.com/lipstick/p/123?skuId=456&utm_source=x'),
                         'https://www.nykaa.com/lipstick/p/123?skuId=456')
        for url in ('https://www.nykaa.com/search/result/?q=lipstick',
                    'https://www.nykaa.com/lipstick/reviews/123',
                    'https://nykaa.com.example.com/lipstick/p/123',
                    'https://www.priceinindia.website/external/nykaa.com/123'):
            self.assertIsNone(product_page(url))

    def test_exact_matching_checks_sizes_and_bundles(self):
        self.assertTrue(same_product('Example Gentle Cleanser 236 ml','Buy Example Gentle Cleanser 236 ml Online'))
        self.assertFalse(same_product('Example Gentle Cleanser 236 ml','Example Gentle Cleanser 473 ml'))
        self.assertFalse(same_product('Maybelline Matte Lipstick','Maybelline Matte Lipstick Combo'))
        self.assertTrue(same_product('Example Vitamin C 10% Serum','Example Vitamin C 10% Serum 30 ml'))
        self.assertFalse(same_product('Example Vitamin C 10% Serum','Example Vitamin C 20% Serum 30 ml'))

    def test_title_matching_allows_regional_spelling_and_accents(self):
        self.assertTrue(same_product('CeraVe Moisturising Crème','CeraVe Moisturizing Creme'))
        self.assertFalse(same_product('CeraVe Moisturising Cream','CeraVe Moisturizing Lotion'))

    def test_exact_search_rejects_bundle_in_product_path(self):
        combo = 'https://www.tirabeauty.com/product/example-cream-combo'
        single = 'https://www.tirabeauty.com/product/example-cream'
        with patch.dict('os.environ',{'TINYFISH_API_KEY':'test'}), patch('retailer_pages.requests.get') as get:
            get.return_value.json.return_value = {'results': [
                {'title':'Example Cream','url':combo}, {'title':'Example Cream','url':single},
            ]}
            self.assertEqual([p['url'] for p in search_pages('Example Cream',exact=True)],[single])
