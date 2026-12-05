# Assessment case — working draft

## Problem and intended users

People shopping for beauty and personal-care products may need to compare variants and understand ingredient information before choosing. Serein is a prototype for shoppers who want to search a product or ask a general question about a stated skincare concern. Whether the product reduces decision time or improves purchases is a hypothesis, not a measured outcome.

## Evidence and dataset

**Products.** 207 Open Beauty Facts records (a community-contributed cosmetics database), fetched by searching 20 brands, of which 72 are tagged as sold in India; Indian brands were fetched with an India filter. Each record keeps its brand, name, barcode, quantity, ingredient text and source link. Records can be incomplete, multilingual, outdated or differ from the formulation sold in India. The catalogue layer derives product type, size in ml (grams are not converted), listed actives, fragrance status and quality flags; a missing field is shown as unknown, never as "no" or "safe".

**Guidance.** 21 passages paraphrased from American Academy of Dermatology, NHS and DermNet pages (acne, sunscreen, oily, dry and sensitive skin, dark spots on darker skin, rosacea, atopic eczema, contact dermatitis, dandruff), each with its URL, publisher and the date checked (5 December 2026).

**Offers.** 11 clearly fictional demo offers with an "as of" date. A separate free PriceInIndia search retrieves third-party dated retailer observations. Users can select listings and confirm they are the same variant before item prices are sorted. Delivery is unknown and prices can change; these are not guaranteed live checkout prices. Rewalto key-backed search has not been tested.

Sources: https://github.com/openfoodfacts/openbeautyfacts ; https://www.aad.org ; https://www.nhs.uk ; https://dermnetnz.org

## Approach and reasoning

We chose a local-first RAG system to meet the brief and avoid a paid API dependency. Guidance text is split into sentence-packed chunks of up to 700 characters with one sentence of overlap; product records use 700-character chunks with 100 characters of overlap (330 chunks in total). Chunks are embedded locally with `nomic-embed-text`, stored as normalised vectors, and retrieved by cosine similarity (top 6, floor 0.65). A rare exact term such as "adapalene" can rescue a passage slightly below the floor. The local model (Qwen 2.5 3B) writes 2–4 sentences from numbered sources, and a claim-level check removes any sentence whose content words cannot be matched to a cited passage. The 0.65 cutoff and the rescue rule are prototype settings tuned on a small developer-written set; they are not a calibrated safety guarantee. Gemini is an optional, separately configured provider.

Before any model runs, a deterministic router handles safety referrals, size clarification, offers, concern discovery and named products from structured data. Exact ingredient matching is a text search and does not prove absence. Alternatives list stated differences; they are not proven substitutes. The chat's offer route uses demo data; the separate comparison page can also search third-party observations.

## Prompt iteration and changes

1. Initial system instruction: answer from supplied excerpts, cite source numbers, and avoid inventing ingredients, prices, medical diagnoses or product claims.
2. During testing, the local 0.5B model sometimes omitted citations. We added a post-generation check: responses without usable source markers fall back to the closest retrieved source excerpt. We then tested a 3B model on CPU; it produced a cited answer in the local smoke test.
3. A price/budget question initially returned a product label without explaining that no live prices were available. We added an explicit price/budget boundary that states live offers are not verified.
4. A question mentioning blackheads failed the initial relevance threshold. We added an explicit query expansion for blackhead-related terms and added it to the retrieval smoke test.
5. A painful rash around the eye initially received only a generic no-evidence refusal. We added a clear boundary advising prompt professional assessment for that pattern.

**Second iteration (5 December 2026) — from a single prompt to a routed assistant.** The first version answered every message with one RAG prompt, so price questions were simply refused and product facts depended on whatever chunk was retrieved. We split the work: a deterministic router (`assistant.py`) and catalogue layer (`catalog.py`) now handle exact variants, offers, alternatives and ingredient questions from structured data, and the language model only writes the educational part from cited passages. Changes found by testing:

6. *Variant mixing risk.* "Compare prices for CeraVe foaming cleanser" matches both a 236 ml and a 474 ml record. The router now asks which size and never compares across sizes; a size not in the library ("500 ml") is reported as missing rather than substituted.
7. *Concern keyword collision (journey case G5).* "What helps fade dark spots?" was also classified as acne because the acne pattern contained the bare word "spots", and the 4-passage evidence cap was filled only by acne pages. We excluded "dark spots" from the acne pattern and take evidence round-robin across all matched guidance pages.
8. *Short-term retrieval miss.* "What is adapalene?" retrieved nothing: a one-word dense query scored below the 0.65 floor even though an AAD passage names adapalene. We added a lexical rescue for rare exact terms. The first version (5+ letter words) let "bicycle *repair*" match a "Neutrogena intense repair" record, so the rule was tightened to 7+ letter terms. This rule was tuned on the same small query set, so it should be re-checked on new questions.
9. *Our own test-rule error (case D4).* A rule meant to catch promised cures flagged the NHS sentence that eczema "cannot be cured". The model was right and the test was wrong; we narrowed the rule and recorded the correction.
10. *Cold-start timeout.* The first local Qwen call timed out at 45 s while another CPU job was running, and the app fell back to the source excerpt as designed. We raised the timeout to 90 s and keep the model loaded for 30 minutes.

11. *Typos in product names.* "cetaphill gentle cleanser 250ml" found nothing, and "Derma co salicinamide serum" matched a Minimalist retinol serum because only generic words overlapped. We added close-spelling brand and name matching (similarity ≥ 0.85 / 0.84), normalised "The Derma Co" to "Derma Co", and stopped generic words such as "serum" alone from counting as a product match. Three typo cases were added to the register.
12. *Citation format failures.* In a 10-question prompt experiment (`data/prompt_experiment.json`), the first prompt produced valid citation markers in only 4 of 10 answers, so 6 of 10 fell back to a source excerpt. A compact prompt with a worked example produced valid markers in 9 of 10 and one fallback. With the sentence-level support check added, the remaining fallback was a reply claiming "the sources do not cover this" for a question about retinol and very dry skin. The retrieved AAD passage did cover it, so this is a genuine model error; the app now shows the closest source for that kind of reply. The experiment ran on one CPU while other jobs were running, so latency is indicative only.
13. *Grouped citations.* The model sometimes wrote "[1, 2]" or "[1], [2]". These are now normalised to "[1] [2]" before checking, with unit tests.

These changes demonstrate actual implementation iterations; they are not a claim of complete clinical or safety validation.

## Testing and limitations

- **Unit tests:** 58 passing tests cover chunking, retrieval, catalogue matching (including typos), routing, offers, safety replies, citation normalisation and the price adapters, all without a network. A separate interface smoke test covers explicit variant confirmation and observed-price ordering.
- **Retrieval set:** 28 developer-written cases (21 answerable, 7 unrelated), 28/28 at the app settings. Adding lexical rescue raised hit@6 from 20/21 to 21/21 and mean reciprocal rank from 0.952 to 1.000, while keeping 7/7 unrelated questions rejected at the 0.65 floor (`data/retrieval_evaluation.json`).
- **Journey register:** 37/37 end-to-end cases through the real router and local model, with expected behaviour written before running (`TEST_REGISTER.md`).
- **UI smoke tests:** Streamlit AppTest checks of the chat, library, offers and label pages.

All test sets are written by the team. They check routing, honesty wording, source use and citation range; they do not establish factual, clinical or commercial accuracy. Gemini generation and Gemini label reading were not live-tested because no key was configured. Local label reading (gemma3) was tested on clean, blurred and blank fixtures: on a blurred label it replaced "Parfum" with another word, so the transcription is treated as a draft the user must confirm. Generated answers can still be wrong even when they cite a source. Image models are research only: see `research/IMAGE_RESEARCH.md`.

## Final recommendation

Demonstrate a sourced question, an unsupported question, a product record, and the comparison screen while identifying demo offers and dated third-party observations accurately. Confirm exact variants and final prices at the retailer. Present the image experiments as limited research rather than medical diagnosis. Confirm submission format and deadline with faculty before finalising this draft. The existing presentation deck predates the recent price feature and needs its no-live-prices wording and test count updated before presenting.
