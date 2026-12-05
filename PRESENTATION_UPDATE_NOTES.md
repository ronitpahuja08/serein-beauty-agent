# Presentation update notes

Use `Serein_Presentation_Updated.pptx` for the latest numbers. It adds Aditya's fine-tuning and the harder retrieval test while retaining the existing nested-CV chart. The original `Serein_Presentation.pptx` is preserved. Visually rehearse the revised deck before presenting; automated package integrity and slide text were checked, but rendering was unavailable.

- Slide 3: the 11 fictional demo offers are labelled as demo data. The separate comparison page can search dated PriceInIndia observations; these are not guaranteed current checkout prices.
- Slide 5: the chat's offer route still uses demo offers. The comparison page also supports explicitly selected, user-confirmed variants from the third-party search, ordered by observed item price when eligible.
- Slide 7: the latest local unit run passed 59 tests. The harder retrieval test found the expected source in 17/20 supported queries and rejected 4/10 unsupported queries. These developer-written checks do not establish clinical or commercial validation; retrieval results are not a complete chatbot evaluation.
- Slide 9: dated third-party prices, stock and final checkout prices must be verified; no checkout integration is available. Provider observations do not include delivery fees.
- Slide 8: the chart shows ACNE04 severity accuracy on the same 280 fold-0 test images: most common grade 41.8%, frozen v1 63.2%, frozen v2 68.2%, fine-tuned ConvNeXt-T 80.4% (225/280). The epoch was chosen on a validation slice and the test images were scored once, but this split was used in earlier experiments; severe-class recall is 18/35; one split and one seed; patient independence is unverified. The text also lists the acne-type (66.4%) and SCIN (56.9%) nested cross-validation results. See `research/IMAGE_RESEARCH.md`. Do not claim a 90% overall result.

Suggested demo: show a sourced answer and an unsupported request, then open **Compare offers → Recent retailer search**, search a product, verify exact packs by opening the provider listings, select matching listings and confirm before showing the sorted observed item prices. If the provider is unavailable, use demo offers and identify them as fictional. Have the screenshots as a backup. Never upload a face photograph during the demo.

The case remains a draft. The course brief does not settle the separate upload format or destination, so those must be confirmed independently.
