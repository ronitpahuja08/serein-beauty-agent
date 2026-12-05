import sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend, catalog, assistant


def P(id, brand, name, size='', ingredients='Aqua, Glycerin', categories='', india=False):
    return {'id': id, 'brand': brand, 'name': name, 'size': size, 'ingredients': ingredients, 'categories': categories,
            'source_url': 'https://world.openbeautyfacts.org/product/' + id, 'india_tagged': india, 'retrieved_at': '2026-12-05'}


PRODUCTS = catalog.enrich([
    P('1', 'CeraVe', 'Foaming Cleanser', '236ml', 'Aqua, Niacinamide, Ceramide NP, Glycerin'),
    P('2', 'CeraVe', 'Foaming cleanser', '474 ml', 'Aqua, Niacinamide, Ceramide NP, Glycerin'),
    P('3', 'CeraVe', 'Blemish control cleanser', '236 mL', 'Aqua, Salicylic Acid, Niacinamide'),
    P('4', 'Mamaearth', 'Rice Face Wash', '100 ml', 'Aqua, Niacinamide, Parfum', india=True),
    P('5', 'The Derma Co', 'Sali-cinamide Anti-acne Serum', '30 ml', 'Aqua, Salicylic Acid, Niacinamide', india=True),
    P('6', 'Plum', 'Green Tea Serum', '30 ml', 'Aqua, Niacinamide, Fragrance', india=True),
    P('7', 'Nivea', 'Herbal essences', '', 'milk', 'en:milk-substitutes'),
])
OFFERS = [{'product_id': '1', 'seller': 'Demo A', 'price': 700, 'delivery': 100, 'stock': 'In stock', 'as_of': 'x'},
          {'product_id': '1', 'seller': 'Demo B', 'price': 750, 'delivery': 0, 'stock': 'In stock', 'as_of': 'x'},
          {'product_id': '1', 'seller': 'Demo C', 'price': 500, 'delivery': None, 'stock': 'Unknown', 'as_of': 'x'}]
GUIDE = [{'id': 'guide-acne-nhs-0', 'kind': 'guidance', 'title': 'Acne (NHS)', 'url': 'https://www.nhs.uk/conditions/acne/', 'text': 'Salicylic acid is an option.'},
         {'id': 'guide-dry-skin-relief-aad-0', 'kind': 'guidance', 'title': 'Dry skin', 'url': 'https://www.aad.org/x', 'text': 'Choose fragrance-free.'}]
CTX = {'docs': GUIDE, 'vectors': None, 'products': PRODUCTS, 'offers': OFFERS, 'provider': 'Quick source summary'}


class CatalogTests(unittest.TestCase):
    def test_size_parsing_keeps_unknown_units_unknown(self):
        self.assertEqual(catalog.parse_size('236 mL')[2], 236)
        self.assertEqual(catalog.parse_size('1L')[2], 1000)
        self.assertIsNone(catalog.parse_size('50g')[2])       # grams are not converted to ml
        self.assertEqual(catalog.parse_size('177'), (None, None, None))  # no unit -> unknown

    def test_product_type_rules(self):
        self.assertEqual(PRODUCTS[0]['type'], 'cleanser')
        self.assertEqual(PRODUCTS[4]['type'], 'serum')
        self.assertIn('category may be wrong', PRODUCTS[6]['flags'])

    def test_fragrance_not_listed_is_not_absent(self):
        self.assertEqual(PRODUCTS[0]['fragrance'], 'not listed in record')
        self.assertEqual(PRODUCTS[3]['fragrance'], 'listed')

    def test_ambiguous_variant_asks_and_size_resolves(self):
        self.assertEqual(catalog.resolve_variant('CeraVe foaming cleanser', PRODUCTS)['status'], 'clarify')
        r = catalog.resolve_variant('CeraVe foaming cleanser 236 ml', PRODUCTS)
        self.assertEqual((r['status'], r['product']['id']), ('exact', '1'))

    def test_missing_size_is_never_substituted(self):
        r = catalog.resolve_variant('CeraVe foaming cleanser 1000 ml', PRODUCTS)
        self.assertEqual(r['status'], 'clarify'); self.assertEqual(r['size_mismatch'], 1000)

    def test_follow_up_picks_candidate(self):
        cands = catalog.resolve_variant('CeraVe foaming cleanser', PRODUCTS)['candidates']
        self.assertEqual(catalog.pick_from_candidates('474 ml', cands)['id'], '2')
        self.assertIsNotNone(catalog.pick_from_candidates('the first one', cands))
        self.assertIsNone(catalog.pick_from_candidates('banana', cands))

    def test_common_word_brand_needs_capital(self):
        self.assertIsNone(catalog.detect_brand('a plum coloured serum', PRODUCTS))
        self.assertEqual(catalog.detect_brand('Plum serum', PRODUCTS), 'plum')

    def test_offers_rank_known_totals_and_separate_unknown(self):
        known, unknown = catalog.offers_for('1', OFFERS)
        self.assertEqual([o['seller'] for o in known], ['Demo B', 'Demo A'])  # 750 < 800
        self.assertEqual([o['seller'] for o in unknown], ['Demo C'])          # cheaper item but unknown delivery

    def test_alternatives_same_type_and_show_differences(self):
        alts = catalog.alternatives(PRODUCTS[4], PRODUCTS)
        self.assertTrue(all(a['product']['type'] == 'serum' for a in alts))
        self.assertIn('salicylic acid', alts[0]['missing'])

    def test_sentence_chunks_overlap_by_sentence(self):
        text = ' '.join(f'Sentence number {i} has some words.' for i in range(40))
        parts = backend.sentence_chunks(text, 200)
        self.assertGreater(len(parts), 3)
        self.assertTrue(all(len(p) <= 200 for p in parts))
        self.assertEqual(parts[0].split('. ')[-1].rstrip('.'), parts[1].split('. ')[0].rstrip('.'))


class HybridRetrievalTests(unittest.TestCase):
    def test_rare_exact_term_can_pass_slightly_lower_floor(self):
        import numpy as np
        docs = [{'id': f'd{i}', 'kind': 'guidance', 'title': 'T', 'text': 'plain words here'} for i in range(40)]
        docs[0]['text'] = 'Adapalene is a retinoid sold without prescription.'
        vectors = np.zeros((40, 2), dtype=np.float32); vectors[:, 0] = 0.60
        qv = np.array([1., 0.], dtype=np.float32)
        self.assertEqual([d['id'] for d in backend.rank(qv, 'What is adapalene?', docs, vectors)], ['d0'])
        self.assertEqual(backend.rank(qv, 'What is adapalene?', docs, vectors, lexical=False), [])
        self.assertEqual(backend.rank(qv, 'how to repair it', docs, vectors), [])  # short common words never rescue


class RouterTests(unittest.TestCase):
    def test_price_question_clarifies_then_shows_demo_table(self):
        r = assistant.respond('Compare prices for CeraVe foaming cleanser', CTX)
        self.assertEqual(r['intent'], 'clarify'); self.assertEqual(len(r['pending']['ids']), 2)
        r2 = assistant.respond('236 ml', CTX, r['pending'])
        self.assertEqual(r2['intent'], 'offers'); self.assertIn('Demo data only', r2['text'])
        self.assertIn('Demo B', r2['text']); self.assertIn('unknown delivery', r2['text'])
        self.assertTrue(all(row['Data'].startswith('DEMO') for row in r2['table']))

    def test_no_offers_for_variant_is_honest(self):
        r = assistant.respond('price of CeraVe Blemish control cleanser', CTX)
        self.assertIn('no recorded offers', r['text'])

    def test_contains_fragrance_wording(self):
        r = assistant.respond('Does CeraVe foaming cleanser 236 ml contain fragrance?', CTX)
        self.assertIn('not proof', r['text'])
        r = assistant.respond('Does CeraVe Blemish control cleanser contain salicylic acid?', CTX)
        self.assertIn('appears', r['text'])

    def test_discovery_cites_guidance_and_does_not_check_budget(self):
        r = assistant.respond('I have acne, suggest a serum under 600 rupees', CTX)
        self.assertEqual(r['intent'], 'discovery')
        self.assertEqual(r['sources'][0]['kind'], 'guidance')
        self.assertIn('cannot check budget fit', r['text'])
        self.assertIn('Sali-cinamide', r['text'])
        self.assertNotIn('Green Tea Serum', r['text'])  # no acne active on its label

    def test_discovery_without_type_asks_for_it(self):
        r = assistant.respond('I have dry skin', CTX)
        self.assertIn('which product type', r['text'])

    def test_fragrance_filter_for_sensitive_or_dry(self):
        r = assistant.respond('cleanser for dry skin', CTX)
        self.assertNotIn('Rice Face Wash', r['text'])  # parfum listed

    def test_safety_and_empty(self):
        self.assertEqual(assistant.respond('diagnose my rash', CTX)['intent'], 'safety')
        self.assertEqual(assistant.respond('What dose of isotretinoin should I take?', CTX)['intent'], 'safety')
        self.assertEqual(assistant.respond('   ', CTX)['intent'], 'empty')

    def test_general_question_uses_rag_and_refuses_without_evidence(self):
        with patch.object(assistant, 'retrieve', return_value=[]):
            r = assistant.respond('Who won the world cup?', CTX)
        self.assertEqual(r['intent'], 'rag'); self.assertIn('could not find', r['text'])

    def test_follow_up_pronoun_uses_focus_product(self):
        ctx = dict(CTX, focus='3')
        r = assistant.respond('does it contain salicylic acid?', ctx)
        self.assertIn('Blemish control', r['text'])


if __name__ == '__main__':
    unittest.main()


class LabelTests(unittest.TestCase):
    FIX = Path(__file__).resolve().parent / 'fixtures'

    def test_image_quality_flags_blur_and_blank(self):
        status = {f: backend.image_quality((self.FIX / f'{f}.png').read_bytes())['status'] for f in ('label_clean', 'label_blurry', 'no_text')}
        self.assertEqual(status, {'label_clean': 'ok', 'label_blurry': 'blurry', 'no_text': 'unreadable'})

    def test_label_analysis_unknown_is_no_information(self):
        r = backend.analyse_label('INGREDIENTS: Aqua, Glycerin, Salicylic Acid, Parfum, Zyloquinol Extract.', PRODUCTS)
        self.assertEqual(r['count'], 5)
        self.assertIn('salicylic acid', r['actives']); self.assertEqual(r['fragrance'], 'listed')
        self.assertIn('Zyloquinol Extract', r['unknown']); self.assertNotIn('Aqua', r['unknown'])

    def test_label_analysis_finds_identical_record(self):
        r = backend.analyse_label(PRODUCTS[2]['ingredients'], PRODUCTS)
        self.assertEqual(r['closest'][0][1]['id'], '3'); self.assertEqual(r['closest'][0][0], 1.0)

    def test_local_ocr_rejects_bad_input_without_network(self):
        with patch('backend.requests.post', side_effect=AssertionError('no network')):
            with self.assertRaises(ValueError): backend.extract_label_local(b'x', 'image/gif')


class SupportCheckTests(unittest.TestCase):
    EV = [{'title': 'Oily skin', 'text': 'Wash up to twice a day and avoid scrubbing, which can irritate oily skin.'},
          {'title': 'Sunscreen', 'text': 'Choose broad spectrum sunscreen with SPF 30 or higher that is water resistant.'}]

    def test_supported_sentences_get_correct_citation(self):
        text, info = backend.support_check('Choose a broad spectrum sunscreen with SPF 30 or higher. Avoid scrubbing oily skin because it can irritate [1].', self.EV)
        self.assertIn('SPF 30 or higher [2].', text); self.assertIn('irritate [1].', text); self.assertEqual(info['removed'], 0)

    def test_wrong_citation_is_replaced(self):
        text, _ = backend.support_check('Choose broad spectrum sunscreen with SPF 30 or higher [1].', self.EV)
        self.assertIn('[2]', text); self.assertNotIn('[1]', text)

    def test_unsupported_sentence_removed_and_disclosed(self):
        text, info = backend.support_check('Wash oily skin up to twice a day and avoid scrubbing [1]. Vitamin pills cure acne overnight completely.', self.EV)
        self.assertNotIn('Vitamin', text); self.assertIn('left out', text); self.assertEqual(info['removed'], 1)

    def test_mostly_unsupported_answer_falls_back(self):
        text, _ = backend.support_check('Drinking water cures everything. Toothpaste removes pimples quickly. Ice baths reset pores.', self.EV)
        self.assertIsNone(text)


class HealthTests(unittest.TestCase):
    def test_health_reports_missing_ollama_without_raising(self):
        import requests
        with patch('backend.requests.get', side_effect=requests.ConnectionError('down')):
            h = backend.health_check()
        self.assertFalse(h['ollama']); self.assertTrue(all(not ok for _, ok in h['models'].values()))

    def test_health_reports_installed_models(self):
        class R:
            def raise_for_status(self): pass
            def json(self): return {'models': [{'name': 'nomic-embed-text:latest'}, {'name': 'qwen2.5:3b'}]}
        with patch('backend.requests.get', return_value=R()):
            h = backend.health_check()
        self.assertTrue(h['models']['embeddings'][1]); self.assertTrue(h['models']['answers'][1]); self.assertFalse(h['models']['label reading'][1])


class FuzzyMatchTests(unittest.TestCase):
    def test_brand_and_name_typos(self):
        r = catalog.resolve_variant('cerave foamng cleanser 236 ml', PRODUCTS)
        self.assertEqual((r['status'], r['product']['id']), ('exact', '1'))
        self.assertEqual(catalog.detect_brand('mamearth face wash', PRODUCTS), 'mamaearth')

    def test_brand_without_leading_the(self):
        r = catalog.resolve_variant('Derma Co salicinamide serum', PRODUCTS)
        self.assertEqual(r['product']['id'], '5')

    def test_generic_word_alone_is_not_a_product(self):
        self.assertEqual(catalog.resolve_variant('some serum for me', PRODUCTS)['status'], 'none')
