# Serein — Beauty Shopping Assistant

The current web app runs locally with `python serve_web.py` after installing `requirements.txt`. Open `http://127.0.0.1:8502`. The Vercel project uses the repository root, `public/` for its browser app and `api/chat.py` as its Python Function. Set `GEMINI_API_KEY` in Vercel's server environment before deployment. The hosted chat uses Gemini embeddings automatically, while the local Streamlit launcher remains available. Match deployment settings to the provided `vercel.json`.

The current app opens with a short optional profile survey, followed by one chat. Use the attachment button or **Take a photo** from the composer. A shopper can ask for a named product, confirm matching offers by number, or describe a concern and answer questions about age and budget. Gemini photo review requires the separate checkbox and is limited to apparent shine or flakes. The shopping shortlist is based on concerns the shopper states and on cited label records.

For a hosted deployment, install `requirements.txt` and run `streamlit run app.py --server.address 0.0.0.0`. Use platform secrets or copy `.env.example` to `.env`. Set `GEMINI_API_KEY` for Gemini answers and optional photo review. Set `EMBED_PROVIDER=gemini` if the host has no Ollama service. The existing benchmark numbers apply to the original Ollama embedding configuration. The first run builds a local vector cache in the project's writable `data` directory. The app uses Streamlit session state for the profile and conversation. Camera access requires localhost or HTTPS. The TinyFish key entry is reserved and the app currently uses PriceInIndia and the supported brand endpoints for retailer data.

The implementation notes below document the earlier multi-page prototype and its evaluation. Its page names and visible model controls are historical.

A local-first Streamlit prototype for the Origins of AI and Chatbot Making project. It contains a RAG pipeline, a routed shopping conversation (exact variants, demo offer comparison, alternatives, ingredient questions, concern-based discovery), a product library, and an ingredient text check. The 207 product records (72 tagged by contributors as sold in India) are community-contributed Open Beauty Facts data, retrieved on the date listed in the interface; details may be incomplete or may not match an Indian-market variant.

## Run on Windows

1. Install Python 3.11 or 3.12 and Ollama (https://ollama.com/). In a terminal, run `ollama pull nomic-embed-text` and `ollama pull qwen2.5:3b`.
2. In this folder run `py -3.12 -m venv .venv`, then `.venv\Scripts\python -m pip install -r requirements.txt`.
3. Start Ollama, then run `.venv\Scripts\python -m streamlit run app.py`. Open the local URL shown. The first chat question creates a local embedding index and can take several minutes; later queries reuse it.

On the computer used to build this project, double-click `Start-Serein.bat` to use the already-installed bundled Python and local dependencies instead of steps 2–3. Keep its terminal open while using the app. If the bundled runtime is updated or the project is moved, use the standard setup above.

## Gemini (optional)

The default answer model is the free local Qwen 2.5 3B through Ollama. A source-summary fallback is available as a separate mode. To use Gemini, choose Gemini in the sidebar and enter a key for the browser session, or set `GEMINI_API_KEY` in the environment before starting Streamlit. `GEMINI_MODEL` can override the default `gemini-2.5-flash`. Do not store or share keys in this project. Gemini free-tier eligibility, quotas, model availability, data processing and billing depend on the account and can change; review https://ai.google.dev/gemini-api/docs/pricing. Chat questions and retrieved source text are sent to Google when Gemini is selected. Product-label image OCR also sends the image to Gemini only after clicking the button. Never upload face photos. Gemini cannot be tested without a key.

## How a chat message is answered

`assistant.py` routes each message with explicit rules (no LLM decides facts):

1. **Safety** — diagnosis requests, prescription doses and urgent eye symptoms get a fixed referral reply.
2. **Clarification follow-up** — if the bot asked “which size?”, the reply (“236 ml”, “the second one”) resolves the variant.
3. **Offers / price / stock** — needs one exact variant (`catalog.resolve_variant`). Different sizes are never mixed. Demo offers are ranked by delivered total; offers with an unknown delivery fee are listed separately and never called cheapest. Every row is labelled DEMO.
4. **Alternatives** — same product type, ranked by shared label-listed actives; differences are listed; no equivalence claim.
5. **“Does it contain …?”** — exact text check of the recorded ingredient list. “Not found” is never reported as “absent” or “free from”.
6. **Stated concern** (acne, oily, dry, sensitive, sun, dark spots, dandruff, eczema, rosacea) — the matching NHS/AAD/DermNet passages are cited, then a label-based shortlist is built with filters that the cited passage justifies (e.g. salicylic acid for acne; no listed fragrance for dry/sensitive skin). Budgets are acknowledged but never “checked”, because no verified prices exist.
7. **Named product** — structured record facts (size, type, listed actives, fragrance status, India tag, data caveats).
8. **Everything else** — retrieval-augmented answer, or a refusal when nothing relevant is retrieved.

## Find products beyond the saved catalogue

The sidebar's **Search online for named products** option is on by default. In chat, use a product-specific request such as `Find product Bioderma Sensibio H2O` or `Find Cetaphil cleanser 125ml`. Serein sends that product query to Open Beauty Facts and PriceInIndia, then displays separate product-record candidates with ingredients and sources, and retailer-listing candidates with observed prices when returned. The records are not automatically merged into the local RAG index or verified as identical to retailer listings. A missing ingredient list remains unknown; check the original pack and retailer's final price. The providers receive the search query; turn off the option for local-only product records, and do not include health or personal information in product searches. The routing filter avoids common personal or health-history phrases but cannot guarantee detection of all sensitive text. This lookup does not require Ollama or Gemini, although other chat paths do.

Search is limited to the external sources' actual coverage and availability. It is not a direct Nykaa scraper, does not promise all products or ingredient lists, and the user's selected retailer link may be an affiliate redirect. External data is community-contributed or third-party and may be outdated, incomplete or for a different market. Search results are candidates, not recommendations, medical advice, or a guarantee of product identity.

## Features and boundaries

- RAG: 21 educational passages (12 full-page paraphrases of AAD, NHS and DermNet pages, checked 5 December 2026) plus product records are chunked (guidance: sentence-packed ≤700 characters with one-sentence overlap; products: 700/100 characters), embedded with local nomic-embed-text, stored in `data/index.npz` and retrieved by cosine similarity with a 0.65 floor, plus a small lexical rescue for rare exact terms such as “adapalene”. Local Qwen 2.5 3B generates answers from retrieved passages; answers without valid citation markers fall back to the source excerpt. Gemini is optional and has not been tested without a key.
- Product library: real snapshot data from Open Beauty Facts, with source links, filters for type, listed active, India tag and fragrance. Product type, size and listed actives are derived deterministically in `catalog.py`. Not independently validated for Indian availability. Run `python fetch_products.py` to refresh; the next chat question rebuilds the index.
- Offer comparison: **fictional sample prices and retailers** (`data/demo_offers.json`, each row stamped “fictional sample”), user-entered prices, recent PriceInIndia search results, or dated Rewalto observations (key-backed search untested). PriceInIndia search needs no key and returns dated observations across retailers including Nykaa; the provider says it refreshes hourly. Users can select listings and explicitly confirm that the exact product and pack match; the app then sorts eligible, in-stock INR item prices observed within 48 hours. It excludes unknown, stale and unavailable observations and never claims a lowest delivered total. Results can be different variants or bundles, exclude delivery and discounts, and may change before checkout. Its links may be affiliate links. No checkout is connected.
- Ingredient checker: exact text matching; failure to match is not proof an ingredient is absent. Optional Gemini image transcription must be checked against the original label.
- Medical: educational information only; not diagnosis or personalised treatment. Experimental image models are not connected to the assistant.

## Tests

From this folder, with dependencies installed:

- `python -m unittest discover -s tests -v` — unit tests for chunking, retrieval, catalogue matching, routing, offers and the price adapter (no network).
- `python tests/prompt_experiment.py` — compares three answer prompts on ten questions → `data/prompt_experiment.json` (slow on CPU).
- `python tests/evaluate_retrieval.py` — retrieval smoke set plus a threshold / boost / lexical-rescue comparison → `data/retrieval_evaluation.json`.
- `python tests/evaluate_journeys.py "Local Ollama"` — 37-case end-to-end journey register through the real router and model → `data/test_register.json` and `TEST_REGISTER.md`.
- From the parent `tell-m` folder: `python outputs/beauty-agent/tests/ui_smoke.py` (also `chat_smoke.py`, `offers_smoke.py`, `price_ui_smoke.py`, `current_price_ui_smoke.py`) — Streamlit AppTest smoke tests.

The product-data source is Open Beauty Facts, © Open Beauty Facts contributors. Its database is available under ODbL; review https://world.openbeautyfacts.org/terms-of-use and applicable share-alike/attribution obligations before reuse. Individual images have separate terms.


## Verification summary

Last run on 5 December 2026, on the final code:

- 64 unit tests pass (no network).
- Retrieval set: 28/28 at the app settings; lexical rescue raised hit@6 from 20/21 to 21/21 while keeping 7/7 unrelated questions rejected.
- Journey register: 37/37 with Local Ollama (`TEST_REGISTER.md`).
- Prompt experiment: answers that had to fall back to a source excerpt dropped from 6/10 (first prompt) to 1/10 (compact prompt with a worked example and the sentence-level support check).
- Chunk sweep (`python tests/chunk_sweep.py` → `data/chunk_sweep.json`): guidance chunk size 300/500/700/1000 chars × 0/1/2 overlap sentences × k 3/6/10. The app's 700 chars + 1 sentence ties for best (21/21, MRR 1.0, 7/7 rejected). 1000-char chunks miss one supported query and accept one unrelated query. k barely matters on this set.
- Hard retrieval set (in `tests/evaluate_retrieval.py`, results under `hard_set`): 30 harder queries, expected sources written before the run. 17/20 supported found (MRR 0.825); 4/10 unsupported rejected. Hinglish queries retrieve nothing (English-only embedder), one paraphrase misses, and near-scope questions (retinol in pregnancy, coconut oil as sunscreen) retrieve related passages, so retrieval thresholds alone cannot abstain on them.
- Image research (not used by the chatbot): fine-tuned ConvNeXt-T scored 225/280 (80.4%) on the ACNE04 fold-0 test set, up from 191/280 for the best frozen-feature model. It is below the 90% target; see `research/IMAGE_RESEARCH.md`.
- The app was opened in a browser and the chat (clarification, demo offers, cited answer, typo match, safety referral), product library, offers, ingredient check and image research pages were exercised. Backup screenshots are in `presentation/screenshots/`.

These checks are written by the team and cover only the scenarios in `tests/`; they do not establish production readiness, clinical safety or accuracy across all skin concerns. Gemini generation and Gemini label reading were not live-tested because no key was configured.
