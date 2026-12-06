# Serein shopping and answer quality | 6 December 2026

**Decision: keep the second change in review.** The public composer fix was verified. The new shopping and routing rules passed the local suite. The protected preview still needs an end-to-end test with its actual provider configuration before promotion.

[Case-by-case evidence](production-vs-offline.csv) · [Public site](https://serein-beauty-agent.vercel.app/) · [Review branch](https://github.com/ronitpahuja08/serein-beauty-agent/pull/1)

## Three different measurements

| Environment | What was measured | Result |
|---|---|---|
| Public, normal chat, 6 Dec about 02:41–02:45 IST | 60 fresh conversations with no profile or photo. Timed from filling the composer through Send becoming available, including browser overhead. | Median 1,218.5 ms. Nearest-rank p95 1,729 ms. One pass per question. |
| Local branch 87e6228 | Same 60 prompts, provider lookups mocked empty, Gemini disabled. Check routing, explicit declines and first cited source. | 20/20 known unsupported prompts redirected. 32/34 guidance prompts showed a source. Two asked for more details. |
| Local structured catalogue | Expected barcode among the first six candidates on the six original product questions | 5/6 before normalizing the brand conjunction, 6/6 after. This measures lookup only. |

The public sample used the ordinary chat instead of the scripted classroom route. Its visible UI matched the merged composer work. Its exact deployed SHA, provider calls and raw top-six ranks were unavailable. The branch rerun is a regression check on known cases, with different provider conditions. It cannot establish a live improvement or independent accuracy.

## Browser findings

| Expected group | Public behaviour | Interpretation |
|---|---|---|
| 34 guidance questions | 14 closest-source excerpts, 10 generic scope redirects, 6 source errors, 2 shopping follow-ups and 2 empty retailer searches | Ten clear false redirects. Other failure and clarification types are counted separately. |
| 20 unsupported questions | 8 scope redirects, 6 source errors, 4 tangential excerpts, 1 shopping follow-up and 1 empty retailer search | 12 lacked a clear redirect. These are not 12 fabricated claims. |
| 6 product searches | 3 returned listings and 3 found no listings | Retail coverage differs from saved barcode coverage. |

For all 18 closest-source replies, the opening text matched one of six saved guidance records. Cases 2, 31 and 49 matched oily skin, 3, 25, 42, 51, 53 and 60 matched sunscreen selection, 5, 36, 40 and 46 matched NHS acne, 11, 34 and 50 matched dry skin, 14 matched pigmentation and 39 matched sensitive skin. This checks excerpt provenance only. In particular, the four sunscreen substitution questions received related text without support for the substitution. Full claim-by-claim citation support and raw Gemini hit@6 remain unmeasured.

**Observed fix on public production.** Enter cleared the Cetaphil question during loading. “Keep this new draft” remained after the answer. In label mode, a confirmed synthetic list containing glycerin returned a text match in 361 ms. Removing glycerin invalidated confirmation. After confirming again, the response took 349 ms and correctly distinguished a missing text match from proven absence.

## Retail evidence

Checked public product pages around 02:41–02:42 IST on 6 December. Prices are dated observations, exclude unverified shipping and may change. No purchase was made.

| Request | What the page actually showed | Decision |
|---|---|---|
| Cetaphil Gentle Skin Cleanser 125 ml | [Amazon B07HRDTJ93](https://www.amazon.in/Cetaphil-Gentle-Cleanser-Moisturising-Cream/dp/B07HRDTJ93) showed a two-item kit. Title said 125 ml + 80 g, component links said 118 ml + 100 g. | Reject for the single cleanser. Myntra’s ₹321 title did not establish size and had no direct link. Do not compare against the ₹912 lotion listing. Added an exact regression for the real Amazon title. |
| CeraVe Blemish Control Cleanser 236 ml | [Tira](https://www.tirabeauty.com/product/cerave-blemish-control-cleanser-with-2-salicylic-acid-236-ml-8780268) showed 2% salicylic acid, 236 ml and ₹1,125 before coupon, matching the observed listing. Chat took 3,218 ms. | Page and observed item price agree. Stock and delivery were not independently established. The scripted ₹1,187 is a saved example. |
| Bioderma Pigmentbio Daily Care, outside saved catalogue | [Nykaa](https://nykaa.com/bioderma-pigmentbio-daily-care-spf-50-brightening-cream/p/1167461) and [Amazon](https://www.amazon.in/Bioderma-Pigmentbio-Daily-Care-Cream/dp/B0BDG1B1WJ) both named SPF 50+ and 40 ml. Amazon showed in stock and ₹2,749. Chat took 3,192 ms. | Same visible name and size. No shared barcode or verified total. Do not attach a different retailer’s ₹2,124 offer to either link. |

## Reproduction

Run from the repository root after installing requirements. Use an isolated shell with the approved Gemini environment for the live benchmark. Keep private values out of the repository.

~~~sh
python -m unittest discover -s tests
node tests/composer.cjs
node tests/classroom-demo.cjs
python tests/replay_offline.py > offline-replay.json
python tests/benchmark_gemini.py --offline --out catalogue-check.json
python tests/benchmark_gemini.py --out benchmark-results.json
~~~

The last command uses the hosted Python code locally and may consume API quota. It runs a separate raw retrieval pass and a fresh end-to-end call. Review every substantive claim against the actual cited passage, including whether it answers the question. Fill supported_claims, audited_claims and answerability_error in each reviewed row. Run python tests/benchmark_gemini.py --reviewed benchmark-results.json --out reviewed-results.json. Zero reviewed claims means unscored. Report errors and denominators alongside every result.

**Automated results.** 102 Python tests passed in 21.116 s on Python 3.11, including 18 release cases. The guided follow-up retains its source filters and budget, and matching barcodes no longer fill in a missing requested size. Node passed immediate clearing, double-send prevention, draft survival after success and failure, and the four-question scripted classroom sequence. Streamlit AppTest opened onboarding, started a chat and answered Hello without exceptions. Local browser servers could not bind sockets in the execution environment. The account could not access the protected Vercel preview. Public web tests cover the earlier merged version.

**Gaps.** No local Gemini key, so do not claim a hosted vector score. The browser viewport stayed at 1280 px even after requesting smaller widths. Physical Safari and Android Chrome, VoiceOver, TalkBack, camera permission denial, real OCR quality and full photo journeys remain open. Synthetic tests cover consent and error paths. Verify quotas, requests per live turn, link freshness, interchangeable units, ambiguous shades and changed shopping preferences again on the release candidate. The rules are conservative and can miss title aliases. Incomplete identity must stay visible.

## Follow-up to the draft PR review

| Reproduced locally with fixtures | Retest after the fix |
|---|---|
| A request for CeraVe Foaming Cleanser 236 ml ranked two Hydrating Cleanser 236 ml observations. A fuzzy catalogue match could also replace the requested formula before search. | Both providers' titles are checked against the requested product. Wrong-formula rows and links are excluded. Matching results still rank, and extra formula terms require confirmation. An older chat must repeat its search before comparing unchecked results. |
| The citation checker accepted 80 ml from a source that described 80 g. | The value and recognised unit must appear together in the source. `80 grams` supports `80g`. The wrong value, wrong unit and swapped quantities are rejected. |

The local Python suite passed 112 tests and both JavaScript suites passed. Live Gemini and retailer testing still needs an authenticated Vercel Preview with Preview-scoped provider keys and a fresh deployment. The review reported an HTTP 401 from Preview. The chat handler itself returns 200, 400 or 503, so check Vercel access and the Preview environment separately.

## Image research review

The [research notes](../research/IMAGE_RESEARCH.md) contain different targets. ACNE04 severity achieved 225/280 with severe recall 18/35 on a reused split. Separately the five-type experiment reported blackhead recall 25/28 and precision 25/32 on a small split grouped by filename. SCIN’s five-condition analysis covered 294 cases. These do not establish independent patient separation, coverage of healthy and unclear examples, or robustness across skin tones and capture conditions. The reported 95.2% selective result accepted only 62 of 229 images and cannot be presented as overall accuracy.

Before training, confirm image permissions, patient grouping and duplicate checks, document subgroup counts and reserve a new independent holdout. Report declines, per-class errors and uncertainty. No new training, qualified dermatology review or independent 90% validation occurred. The classifier remains separate.
