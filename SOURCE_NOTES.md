# Product and price source check

Checked 5 December 2026. `fetch_products.py` queried the public Open Beauty Facts search endpoint for several brands and produced 100 entries with a name, brand, barcode and ingredient text. These are community-submitted records, not a vetted Indian retail catalogue. They are snapshots and may contain errors, missing quantities, language differences and obsolete formulations. URLs on each item go to the original record. Some searches returned little or no coverage for Indian brands.

The Open Beauty Facts cosmetics API does not supply the requested verified cross-platform Indian offers through the checked product endpoint. Amazon India's Creators API documents product search and offers but requires eligible account credentials and access. Nykaa offer access has not been verified. Consequently the comparison screen uses obviously fictional stores and prices, not a live source. No price or availability claim should be inferred from it.

Sources: https://github.com/openfoodfacts/openbeautyfacts ; https://openfoodfacts.github.io/documentation/docs/Product-Opener/api/tutorials/scanning-cosmetics-pet-food-and-other-products/ ; https://affiliate-program.amazon.in/creatorsapi/docs/en-us/api-reference/operations/search-items ; https://affiliate-program.amazon.in/creatorsapi/docs/en-us/api-reference/resources/offersV2

The educational source collection is a small set of concise paraphrases of linked American Academy of Dermatology pages. Review source wording and reuse terms before redistribution. Retrieval/generation is not clinically validated, and semantic similarity alone does not guarantee that a cited passage supports a generated statement.
# Catalogue expansion

The current catalogue contains data from [Open Beauty Facts](https://github.com/openfoodfacts/openbeautyfacts), made available under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). Individual database contents are subject to the applicable database contents terms. We sourced 993 additional labelled skincare records from the [published TSV export](https://fr.openbeautyfacts.org/data/fr.openbeautyfacts.org.products.csv) and kept the earlier records, for 1,200 distinct barcodes. Preserve source attribution when reusing this catalogue. Product images were not imported in the expansion.

A second import selected 300 makeup-related records from the same export, bringing the catalogue to 1,500 barcodes. Live retailer product pages are found through [TinyFish Search](https://github.com/tinyfish-io/tinyfish-cookbook#rest-api). Retailer coverage is limited to the configured product-page URL patterns. Listings and label records may refer to different variants and require confirmation.
