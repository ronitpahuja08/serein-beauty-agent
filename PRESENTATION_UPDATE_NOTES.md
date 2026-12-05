# Presentation update notes

The current `Serein_Presentation.pptx` has been updated to mention dated retailer observations and 59 unit tests. The notes below explain the current slide content and points to cover while presenting:

- Slide 3: the 11 fictional demo offers are labelled as demo data. The separate comparison page can search dated PriceInIndia observations; these are not guaranteed current checkout prices.
- Slide 5: the chat's offer route still uses demo offers. The comparison page also supports explicitly selected, user-confirmed variants from the third-party search, ordered by observed item price when eligible.
- Slide 7: the latest local unit run passed 59 tests; do not present these developer-written tests as a clinical or commercial validation. The existing 37-case journey and 28-case retrieval results refer to earlier runs documented in `TEST_REGISTER.md` and `README.md`.
- Slide 9: dated third-party prices, stock and final checkout prices must be verified; no checkout integration is available. Provider observations do not include delivery fees.
- Image results on slide 8 are the existing repeated nested cross-validation estimates. The newer nonlinear experiment uses different folds and did not improve the stronger earlier severity estimate; see `research/IMAGE_RESEARCH.md`. Do not claim a 90% overall result.

Suggested demo: show a sourced answer and an unsupported request, then open **Compare offers → Recent retailer search**, search a product, verify exact packs by opening the provider listings, select matching listings and confirm before showing the sorted observed item prices. If the provider is unavailable, use demo offers and identify them as fictional. Have the screenshots as a backup. Never upload a face photograph during the demo.

The case remains a draft. The course brief does not settle the separate upload format or destination, so those must be confirmed independently.
