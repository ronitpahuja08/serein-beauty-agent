# Assessment case — working draft

## Problem and intended users

People shopping for beauty and personal-care products may need to compare variants and understand ingredient information before choosing. Serein is a prototype for shoppers who want to search a product or ask a general question about a stated skincare concern. Whether the product reduces decision time or improves purchases is a hypothesis, not a measured outcome.

## Evidence and dataset

**Products.** Open Beauty Facts supplied 1,500 unique barcode records, 240 tagged by contributors as sold in India. The original 20-brand search was expanded using a filtered export, including makeup. Records require a name, brand and ingredient text, with barcode deduplication. The India tag is not proof of availability or formulation. Missing label information remains unknown.

**Guidance.** The 21 attributed AAD, NHS and DermNet summaries yield 44 overlapping passages. The hosted backend embeds only this guidance with Gemini. Product records and retailer listings are matched separately.

**Offers.** TinyFish finds direct retailer links and PriceInIndia provides dated stock and item prices. A public search for one cleanser linked to an Amazon kit with contradictory quantities. Our review branch separates kits, rejects conflicting variants and asks for confirmation when evidence is incomplete. It ranks eligible in-stock INR item prices up to 48 hours old. Unknown delivery stays unknown.

Sources: https://github.com/openfoodfacts/openbeautyfacts ; https://www.aad.org ; https://www.nhs.uk ; https://dermnetnz.org

## Deployed design and rationale

The web chat calls a Vercel Python function that routes shopping, guidance and opt-in transcription separately. Gemini embeds questions and guidance with gemini-embedding-001 by default. NumPy compares normalized vectors by cosine similarity. Up to six passages supply numbered evidence. Citation word overlap is a heuristic. When evidence is insufficient, decline or explain the narrow limit of a related source. Shoppers review label text before a literal ingredient check. The Streamlit entry point shares the shopping router.

## Original local design and prompt experiments (historical)

We chose a local-first RAG system to meet the brief and avoid a paid API dependency. Guidance text is split into sentence-packed chunks of up to 700 characters with one sentence of overlap; product records use 700-character chunks with 100 characters of overlap (330 chunks in total). We tested this choice with a sweep of guidance chunk sizes (300, 500, 700 and 1,000 characters), overlaps (0, 1 and 2 sentences) and top-k (3, 6, 10) on the retrieval set (`tests/chunk_sweep.py`, `data/chunk_sweep.json`). 700 characters with one sentence of overlap tied for best (21/21 answerable questions found, mean reciprocal rank 1.0, 7/7 unrelated questions rejected), level with 500 characters and no overlap. 1,000-character chunks missed one answerable question and let one unrelated question through, because a large chunk mixes several topics. 300-character chunks missed one question at top-3 (with 0 or 2 sentences of overlap), because facts were split across chunks. Top-k made almost no difference, because the right source was nearly always ranked first. These differences come down to one or two questions out of 21, so the sweep supports the setting without proving it. Chunks are embedded locally with `nomic-embed-text`, stored as normalised vectors, and retrieved by cosine similarity (top 6, floor 0.65). A rare exact term such as "adapalene" can rescue a passage slightly below the floor. The local model (Qwen 2.5 3B) writes 2–4 sentences from numbered sources, and a claim-level check removes any sentence whose content words cannot be matched to a cited passage. The 0.65 cutoff and the rescue rule are prototype settings tuned on a small developer-written set; they are not a calibrated safety guarantee. Gemini is an optional, separately configured provider.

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

**Third iteration (5 December 2026): a harder test set found new failures.** Our original sets all passed, so they could not show where the system breaks. We wrote 30 harder queries (paraphrases, Hinglish, typos, Indian brands and near-scope questions), fixing the expected source for each before the first run. At the app settings, 17 of 20 answerable queries found the right source (mean reciprocal rank 0.825) and only 4 of 10 unanswerable queries were refused. Typos, Indian brands and indirect wording ("itchy rash where my new earring touches", "cheeks go red after spicy food") all worked. The failures:

14. *Hinglish retrieves nothing.* "oily skin ke liye kya karna chahiye" and "sunscrn spf kitna hona chahiye" scored below the 0.65 floor because `nomic-embed-text` is an English model. For Indian shoppers this is the most important gap. The fix is to translate or normalise the query before retrieval, or use a multilingual embedding model. Not yet fixed.
15. *Paraphrase miss.* "My face gets super shiny by afternoon" did not retrieve the oily-skin pages because no words overlap. Query rewriting or plain-language topic tags would address it. Not yet fixed.
16. *Retrieval cannot refuse near-scope questions.* "Is retinol safe during pregnancy?", "Is coconut oil a good sunscreen?" and "What is the best laser treatment for acne scars?" retrieved related passages that do not answer them. A similarity threshold cannot separate "related" from "answers the question", so the fix is an answerability check before generating: ask whether the passages actually answer the question, and decline if not. The pregnancy question is also a health-safety case. This test covers retrieval only; we did not test whether the full chatbot declined these at the answer stage.

**An AI-tool error in our own process.** While improving the image experiment, the AI assistant we used stated that published ACNE04 results "top out around 84–87%" and wrote a similar claim into the research report. We tried to verify it, but the original paper could not be retrieved, so we removed the claim rather than keep an unverified number. An earlier chat reply had also miscounted severe predictions (37 instead of 46); that correction is recorded in `research/IMAGE_RESEARCH.md`.

These changes demonstrate actual implementation iterations; they are not a claim of complete clinical or safety validation.

## Earlier local tests and limitations (historical)

- **Unit tests:** 59 passing tests cover chunking, retrieval, catalogue matching (including typos), routing, offers, safety replies, citation normalisation and the price adapters, all without a network. A separate interface smoke test covers explicit variant confirmation and observed-price ordering.
- **Retrieval set:** 28 developer-written cases (21 answerable, 7 unrelated), 28/28 at the app settings. Adding lexical rescue raised hit@6 from 20/21 to 21/21 and mean reciprocal rank from 0.952 to 1.000, while keeping 7/7 unrelated questions rejected at the 0.65 floor (`data/retrieval_evaluation.json`).
- **Chunk sweep:** 36 settings (4 chunk sizes × 3 overlaps × 3 top-k). The app's setting ties for best; see "Approach and reasoning".
- **Hard retrieval set:** 30 harder queries with expected sources fixed before running. 17/20 answerable found (MRR 0.825), 4/10 unanswerable refused; failures analysed as items 14–16 above (results under `hard_set` in `data/retrieval_evaluation.json`).
- **Journey register:** 37/37 end-to-end cases through the real router and local model, with expected behaviour written before running (`TEST_REGISTER.md`).
- **UI smoke tests:** Streamlit AppTest checks of the chat, library, offers and label pages.

All test sets are written by the team. They check routing, honesty wording, source use and citation range; they do not establish factual, clinical or commercial accuracy. Gemini generation and Gemini label reading were not live-tested because no key was configured. Local label reading (gemma3) was tested on clean, blurred and blank fixtures: on a blurred label it replaced "Parfum" with another word, so the transcription is treated as a draft the user must confirm. Generated answers can still be wrong even when they cite a source.

**Image research (separate from the chatbot).** Earlier image models froze a pretrained network on 224-pixel crops and reached 71.9% on ACNE04 acne severity in nested cross-validation (191/280 on the official test split). Fine-tuning the whole network (ConvNeXt-Tiny) at 448 pixels, with lesion count as an extra training target, scored 225/280 (80.4%) on the same 280 test images. The training epoch was chosen on a separate validation slice and the test images were scored once. It falls short of the team's 90% goal: severe acne is still found in only 18 of 35 cases, it is one split and one seed, this test split was used in earlier experiments, and patient independence and skin-tone coverage are unknown. The model is not connected to recommendations and must not assess real users. See `research/IMAGE_RESEARCH.md`.

## Production observations and follow-up

On 60 fresh public chats the median time was 1.22 seconds. Eight of 20 unsupported cases received a scope redirect. Other responses included generic errors and irrelevant excerpts. The branch handled all 20 known cases in an offline replay after targeted changes. Those cases informed development. Raw hosted retrieval accuracy and full claim support remain open. See [methods and evidence](reports/RELEASE_CHECK.md).

## Final recommendation

Demonstrate a cited answer and a refusal in the running Streamlit app. Keep the scripted slide 7 scenario clearly labelled. Verify the release with independent questions and actual retailer pages before relying on comparisons. Keep image classification outside customer recommendations.
